# Solution: Three-Team GPU Sharing Scheme — Audit & Starvation-Prevention Argument

Reference walkthrough for the Session 6.5 Pro-path project. Works entirely
from the two given files — [`../three_team_scheme.yaml`](../three_team_scheme.yaml)
(the governance scheme: 3 namespaces, ResourceQuota + LimitRange +
`scopeSelector` restricting which PriorityClass each namespace's quota
counts, plus 3 PriorityClasses) and [`../running_pods.json`](../running_pods.json)
(5 pods that are claimed to already be running, together requesting exactly
8 GPUs — the full pool).

## Step 1 — Audit each running pod against the scheme, in admission order

Applying the same two-stage check as the Core exercise (LimitRange first,
then ResourceQuota — here scoped by `PriorityClass` via `scopeSelector`) to
each pod in `running_pods.json`, in file order:

| Pod | Namespace | GPU | PriorityClass | LimitRange max (ns) | Result |
|---|---|---|---|---|---|
| `rp-1` | research | 2 | research-training | 2 | **Passes.** 2 &le; 2. Matches `research-quota`'s scope (`research-training`). Counts 2/4 against research's quota. |
| `inf-1` | inference-serving | 3 | inference-critical | 1 | **Fails LimitRange.** 3 > 1 — rejected at the per-pod ceiling stage. ResourceQuota is never consulted for it. |
| `inf-2` | inference-serving | 1 | inference-critical | 1 | **Passes.** 1 &le; 1. Matches `inference-serving-quota`'s scope. Counts 1/4. |
| `exp-1` | platform-experiments | 1 | **inference-critical** | 1 | **Passes LimitRange** (1 &le; 1 — LimitRange doesn't look at PriorityClass at all, only the pod's own resource shape). **Does NOT match** `platform-experiments-quota`'s `scopeSelector` (which only counts `experiment-batch`) — so this quota does not apply to it, and no other quota in the namespace does either. Its GPU usage is **not counted against any cumulative budget at all.** |
| `exp-2` | platform-experiments | 1 | experiment-batch | 1 | **Passes.** 1 &le; 1. Matches `platform-experiments-quota`'s scope. Counts 1/3. |

**Finding 1 — `inf-1` shouldn't have been admitted under this scheme at all.**
It fails the `inference-serving` namespace's own LimitRange max (requesting
3 GPUs against a 1-GPU-per-pod ceiling). Its presence in `running_pods.json`
is either policy drift (created before this LimitRange existed, or via a
path that bypassed normal admission) or a deliberately planted error for
this exercise — either way, a real audit process should flag it immediately
and treat it as a live incident, not routine housekeeping.

**Finding 2 — `exp-1` is the real, dangerous one.** It's a pod in the
`platform-experiments` namespace (conceptually low-value, easily-restartable
work) that has been given the **top-tier `inference-critical` PriorityClass**
— exactly the misconfiguration the chapter warns about. It sails through
LimitRange (LimitRange never looks at PriorityClass, only the resource
shape). It does **not** get counted by `platform-experiments-quota`, because
that quota's `scopeSelector` only counts pods using `experiment-batch` —
`exp-1` isn't in that scope, so this quota doesn't apply to it, and nothing
else in the namespace does either. **The `scopeSelector` did not block
`exp-1` — it just failed to account for it.** This is precisely the
lesson's point: a ResourceQuota `scopeSelector` changes which quota bucket
usage is counted against; it is not an access-control mechanism, and it
provides zero defense against a Pod simply choosing a different
PriorityClass in the first place.

## Step 2 — Why this specific misconfiguration is dangerous, concretely (not hypothetically)

Treat the pool as fully committed at 8/8 GPUs (as the file's own framing
intends — 2+3+1+1+1=8), and consider a new, entirely legitimate
`inference-serving` Pod, `serve-llm-c`, requesting 2 GPUs at
`inference-critical` priority, arriving when the pool is full.

The scheduler can only preempt Pods with **strictly lower** priority than
1,000,000 (`inference-critical`). The eligible pool:

- `rp-1` — research, priority 500,000 (research-training), 2 GPU. **Eligible.**
- `exp-2` — platform-experiments, priority 100 (experiment-batch), 1 GPU. **Eligible.**
- `inf-1`, `inf-2`, `exp-1` — all at priority 1,000,000. **Not eligible** — equal priority is never a valid preemption target, no matter what namespace or actual workload type the Pod represents.

`serve-llm-c` needs 2 GPUs. Evicting `rp-1` alone frees exactly 2 GPUs —
enough on its own, in a single eviction. Evicting `exp-2` alone only frees 1
GPU — insufficient by itself. The scheduler prefers evicting the fewest Pods
necessary, so the realistic outcome is: **`rp-1` (a legitimate
research-training job) gets preempted. `exp-1` — a mislabeled experiment
sitting at the very top priority tier — is never touched, never even
considered.**

**This is the starvation danger stated concretely, not abstractly:** the
scheme's own intended order is "experiments preempted first, research
second, inference never." The `exp-1` misconfiguration inverts this exactly
— a genuinely low-value workload is now permanently immune to preemption
(protected at the same tier as real inference traffic), while a
legitimately mid-tier, more important workload (`rp-1`) is sacrificed in its
place. If more Pods like `exp-1` existed, they could accumulate and
indefinitely occupy GPU capacity that legitimate `research-training` or even
new `experiment-batch` work should have gotten, with **zero visible
symptom** — every Pod shows `Running`, nothing crashes, nothing errors.

## Step 3 — The actual fix

Not a `ResourceQuota` trick. The real fix is Kubernetes' native RBAC support
for a **`use` verb on the `priorityclasses` resource** in the
`scheduling.k8s.io` API group — a `ClusterRole` granting `use` on
`inference-critical` bound only to the `inference-serving` namespace's
service accounts (via a `RoleBinding` referencing the `ClusterRole`), so a
Pod submitted from `platform-experiments` referencing `inference-critical`
is rejected by RBAC at submission time, before it ever reaches LimitRange or
ResourceQuota at all. Sketch:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: use-inference-critical-priority
rules:
  - apiGroups: ["scheduling.k8s.io"]
    resources: ["priorityclasses"]
    resourceNames: ["inference-critical"]
    verbs: ["use"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: inference-serving-may-use-inference-critical
  namespace: inference-serving
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: use-inference-critical-priority
subjects:
  - kind: Group
    name: system:serviceaccounts:inference-serving
    apiGroup: rbac.authorization.k8s.io
```

With this in place, no `platform-experiments` service account can submit a
Pod naming `inference-critical` at all — `exp-1`'s underlying mistake
becomes unsubmittable, not just uncounted.

## Step 4 — The starvation-prevention argument (the project's actual deliverable)

A complete argument for this scheme, once the RBAC fix above is in place:

1. **Inference-serving can never be starved by research or experiments,
   because it's the highest PriorityClass and preemption is one-directional
   by priority** — research-training and experiment-batch Pods can be
   preempted to make room for inference-critical Pods; the reverse can
   never happen, by the "strictly lower priority only" rule alone.
2. **Research can be preempted by inference (an accepted, designed
   trade-off — checkpoint-and-resume workloads), but can never be starved
   by experiments**, since experiment-batch (100) is strictly lower than
   research-training (500,000) — experiments can never preempt research.
3. **Experiments are the only tier that can be preempted by both of the
   other two**, by design — the lowest, most disposable tier, exactly as
   intended, and specifically because it's now RBAC-enforced that only
   genuinely low-priority workloads can ever hold that PriorityClass's
   opposite: nothing can silently masquerade as a higher tier to escape
   being the first thing preempted.
4. **The overlapping quota design (4 + 4 + 3 = 11 against an 8-GPU pool)
   is deliberate, not a bug** — it lets any team burst above a static
   one-third share when others aren't using theirs, with priority and
   preemption (now that PriorityClass access is locked down) resolving real
   contention safely, rather than a rigid, non-overlapping split that would
   waste an idle team's unused headroom.
5. **The genuine risk this scheme still carries** is any future
   misconfiguration of the RBAC bindings themselves (e.g., a new namespace
   added without its own explicit `RoleBinding`, silently defaulting to
   whatever ClusterRoles already grant broad `use` access) — the same class
   of "looks fine, is silently wrong" risk as the original `exp-1` finding,
   just one layer up. A periodic audit (Step 1's table, automated) is the
   ongoing defense, not a one-time fix.

## Verified

`three_team_scheme.yaml` and `running_pods.json` were both re-validated for
this solution:

```
python -c "import yaml; list(yaml.safe_load_all(open('../three_team_scheme.yaml')))"
python -c "import json; json.load(open('../running_pods.json'))"
```

Both load cleanly with no errors. The admission-check reasoning above (LimitRange
max values, ResourceQuota scopeSelector values, PriorityClass values) is read
directly from `three_team_scheme.yaml`'s own manifests, not assumed.
