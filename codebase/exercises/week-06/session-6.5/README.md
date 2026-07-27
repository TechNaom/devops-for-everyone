# Exercise: Quota Gatekeeper

**Session:** 6.5 — Multi-Tenancy on Shared GPU Clusters
**Format:** Self-paced, Python + PyYAML — no live cluster needed.

## The idea

Session 5.4 taught you the scheduler's placement filter: does a node have
enough unclaimed capacity for a Pod, right now. This exercise is about the
check that happens *before* the scheduler ever gets involved, and that
matters most on a shared, quota'd cluster: **admission control**. When two
teams share one namespaced GPU pool, every Pod submission is checked
against that namespace's `ResourceQuota` (a cumulative budget) and
`LimitRange` (a per-pod ceiling) before it's even considered for
scheduling. Get either of those wrong — or not set them at all — and one
team can quietly monopolize an entire shared, expensive GPU node pool.

This exercise has you build a simulator for exactly those two checks,
running them in the same order a real cluster's admission controllers do:

```
1. LimitRange max  -- does THIS ONE POD, by itself, ask for more of any
                       resource than the namespace allows a single
                       container to request? Checked independently of
                       anything else running in the namespace.

2. ResourceQuota    -- if the LimitRange check passes, would ADMITTING
   hard                this pod push the namespace's cumulative usage
                       (already-used + this pod) past its hard cap, for
                       cpu, memory, GPU count, or pod count?

A pod that fails EITHER check is rejected -- no partial credit, and
LimitRange is checked first (a real cluster's LimitRange admission
controller runs before ResourceQuota is ever consulted).
```

## Files

- `quota_manifests.yaml` — realistic `ResourceQuota` + `LimitRange`
  manifests for two namespaces, `research` and `inference-serving`,
  together modeling an 8-GPU shared node pool (4 GPUs hard-capped to each
  namespace). `status.used` is included on each `ResourceQuota`, exactly
  like `kubectl describe resourcequota` would show against a live cluster,
  so the checker has a realistic starting point.
- `pending_pods.json` — 7 pods requesting admission, in order, across both
  namespaces — a mix that will be admitted, rejected by quota, and
  rejected by LimitRange.
- `quota_checker.py` — the script you'll complete. Four `TODO` functions
  are left for you to fill in; YAML loading, the report printer, and the
  CLI entry point are done for you.

## Your task

Open `quota_checker.py` and complete the four `TODO` functions:

1. `parse_quantity(value)` — parse a Kubernetes-style quantity string
   (`"16"`, `"64Gi"`) into a plain `float`.
2. `check_limit_range(pod, limit_max)` — return `(ok, violations)` for
   whether the pod, by itself, fits within the namespace's LimitRange max.
3. `check_resource_quota(pod, quota_used, quota_hard)` — return
   `(ok, violations)` for whether admitting the pod would push the
   namespace's cumulative usage past its ResourceQuota hard cap.
4. `admit_pending_pods(namespaces, pods)` — process every pod in order,
   run both checks (LimitRange first), admit or reject it, and — for
   admitted pods — mutate that namespace's `quota_used` in place so later
   pods in the list see the reduced headroom.

Once all four are implemented correctly, running:

```
python quota_checker.py quota_manifests.yaml pending_pods.json
```

should print one `ADMITTED`/`REJECTED` line per pod (with reasons for
every rejection), a summary count, and final quota usage per namespace.

## Expected output shape

Your output should match this exactly (line for line) once your four
`TODO`s are correctly implemented — this is the real output of the
reference solution against the files in this directory:

```
Quota Gatekeeper -- admission report
============================================================
  [ADMITTED] research          finetune-large     (cpu=4, mem=16Gi, gpu=1)
  [REJECTED] research          finetune-huge      (cpu=6, mem=24Gi, gpu=2)
             -> would push requests.cpu to 20.0 but ResourceQuota hard cap is 16.0 (already using 14.0)
             -> would push requests.memory to 80.0 but ResourceQuota hard cap is 64.0 (already using 56.0)
             -> would push requests.nvidia.com/gpu to 6.0 but ResourceQuota hard cap is 4.0 (already using 4.0)
  [ADMITTED] research          eval-job           (cpu=2, mem=8Gi)
  [REJECTED] research          tiny-sidecar-test  (cpu=1, mem=2Gi)
             -> would push requests.cpu to 17.0 but ResourceQuota hard cap is 16.0 (already using 16.0)
             -> would push requests.memory to 66.0 but ResourceQuota hard cap is 64.0 (already using 64.0)
  [ADMITTED] inference-serving serve-llm-a        (cpu=4, mem=16Gi, gpu=1)
  [ADMITTED] inference-serving serve-llm-b        (cpu=4, mem=16Gi, gpu=1)
  [REJECTED] inference-serving monster-pod        (cpu=8, mem=32Gi, gpu=2)
             -> requests cpu=8 but namespace LimitRange max cpu=4.0 (per-pod ceiling, independent of quota)
             -> requests memory=32 but namespace LimitRange max memory=16.0 (per-pod ceiling, independent of quota)
             -> requests nvidia.com/gpu=2 but namespace LimitRange max nvidia.com/gpu=1.0 (per-pod ceiling, independent of quota)
------------------------------------------------------------
  Total: 7  |  Admitted: 4  |  Rejected: 3

Final quota usage per namespace:
  research:
    cpu:       16.0/16.0
    memory_gi: 64.0/64.0
    gpu:       4.0/4.0
    pods:      8/10
  inference-serving:
    cpu:       14.0/16.0
    memory_gi: 56.0/64.0
    gpu:       4.0/4.0
    pods:      6/10
```

## What to look for in your own output

Notice `tiny-sidecar-test` — a genuinely tiny pod (1 cpu, 2Gi memory, no
GPU at all) — gets rejected purely because `research`'s cpu/memory quota
headroom was already fully consumed by the pods admitted ahead of it in
the list. This is exactly the chapter's "idle GPU time is wasted money and
starved teams block real work" point in miniature: quota exhaustion
doesn't care how small or reasonable a request is, only whether the
namespace has room left. Also notice `monster-pod` fails at the
**LimitRange** stage, before quota is even checked — a single pod asking
for more than any one container is allowed to request, regardless of how
much namespace-wide headroom might otherwise exist.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-06/session-6.5/`](../../solutions/week-06/session-6.5/)
— run the reference `quota_checker.py` against the same
`quota_manifests.yaml` and `pending_pods.json` and confirm your output
matches line for line.

## Verifying it actually runs

There's no live Kubernetes cluster involved anywhere in this exercise —
everything is validated locally:

```
python -m py_compile quota_checker.py
python -c "import yaml; yaml.safe_load(open('quota_manifests.yaml'))"
python quota_checker.py quota_manifests.yaml pending_pods.json
```

The first two commands produce no output if the files are syntactically
valid (a clean Python file and well-formed YAML, respectively). The third
should print the full admission report shown above — no stack traces.

## A note on realism

This simulator captures the two admission-time *checks* correctly — the
per-pod LimitRange ceiling and the cumulative namespace ResourceQuota
budget, checked in the same order a real cluster's admission controllers
apply them. It deliberately leaves out everything else a real cluster
layers on top: `LimitRange` default/defaultRequest injection for pods that
omit `resources` entirely, quota scopes (e.g. scoping a quota to a
particular `PriorityClass`), and the physical scheduler's own node-level
placement filter from Session 5.4, which runs independently, after
admission has already decided whether the pod is even allowed to exist in
this namespace at all. Treat this as building correct intuition for the
admission-time gate, not as a claim that this is the whole story.
