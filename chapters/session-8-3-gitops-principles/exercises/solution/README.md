# Solution: Reconciliation Loop Simulator

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `diff_deployment_names(desired, observed)` | `(to_create, to_delete, common)` — three sets of deployment names | Set difference/intersection on the two dicts' keys: declared-but-not-running, running-but-not-declared, present in both. |
| `diff_fields(desired_dep, observed_dep)` | A list of `(field, desired_value, observed_value)` tuples for every tracked field that differs | Loops over `TRACKED_FIELDS` (`image`, `replicas`) and compares each one directly. |
| `build_plan(desired, observed)` | A list of action dicts (`name`, `action`, `reasons`) | Calls `diff_deployment_names` first, emits a `CREATE` per missing name and a `DELETE` per undeclared name, then calls `diff_fields` on every common name — an `UPDATE` if anything differs, silently skipped (no-op) if not. |

## Sample input / output

Given this repo's `desired_state.json` (four declared deployments) and
`cluster_state.json` (the same cluster, deliberately drifted in four
different ways — one missing, one undeclared, two with mismatched fields,
one already correct):

```
$ python reconcile.py desired_state.json cluster_state.json
GitOps Reconciliation Plan
===========================

+ CREATE (1)
  batch-worker
      declared in Git with image='batch-worker:v1.2.0', replicas=1 -- not running in cluster

- DELETE (1)
  debug-canary
      running in cluster (image='answer-svc:v2.5.0-rc1') but not declared anywhere in Git -- undeclared resource

~ UPDATE (2)
  answer-svc
      image: declared='answer-svc:v2.4.1' but observed='answer-svc:v2.3.9'
  reranker-svc
      replicas: declared=2 but observed=5

(no-op -- already reconciled: 1 deployment(s))
---------------------------
Total actions: 4  |  CREATE: 1  |  DELETE: 1  |  UPDATE: 2
```

## Why each action comes out the way it does

- **`batch-worker` — CREATE.** It's declared in `desired_state.json` with
  a specific image and replica count, but it doesn't exist anywhere in
  `cluster_state.json` at all — nobody ever ran `kubectl apply` for it, or
  it was deleted and never noticed. A GitOps agent creates it on the very
  next reconciliation pass, with zero human involvement — this is
  "pulled automatically" and "continuously reconciled" (two of the four
  OpenGitOps principles this session covers) doing exactly what they're
  supposed to.
- **`debug-canary` — DELETE.** This deployment is running in the cluster
  but has no entry in Git at all — someone almost certainly ran
  `kubectl apply` directly against the cluster to spin up a quick canary
  and never cleaned it up, or never wrote it into the deploy repo in the
  first place. Under a strict GitOps model, the cluster's state is only
  ever supposed to reflect what's declared — so the agent deletes it,
  exactly the enforcement mechanism that makes "what's running matches
  what's in Git, always" actually true rather than aspirational.
- **`answer-svc` — UPDATE (image drift).** The cluster is running
  `v2.3.9` while Git declares `v2.4.1` — maybe a rollback happened by
  hand during an incident and was never reflected back into Git, or the
  agent's last reconciliation pass hasn't run yet. Either way, this is
  precisely the "what was actually serving production at a specific
  moment" question this session's AI-infrastructure section raises: under
  GitOps, `git log` on this deployment's manifest gives you the answer
  directly, and the agent's next pass fixes the drift automatically,
  without anyone having to notice it first.
- **`reranker-svc` — UPDATE (replica drift).** Someone (or some other
  process — an autoscaler outside the GitOps agent's awareness, a manual
  `kubectl scale` during a load spike) changed the running replica count
  to 5 without updating Git's declared count of 2. The agent doesn't ask
  why — it reconciles observed back to declared, which is exactly the
  behavior that makes drift self-correcting instead of something that
  silently persists until a human happens to check.
- **`web-frontend` — no-op.** Every tracked field already matches. This is
  the overwhelming majority case in a healthy GitOps setup — most
  reconciliation passes should find nothing to do at all, which is a
  sign the system is working, not a sign nothing interesting is
  happening.

Notice `diff_deployment_names` runs before any field-level comparison in
`build_plan` — a deployment has to be classified as "should exist and
does" before it's even a candidate for an `UPDATE`. That ordering mirrors
Session 7.1's `diff_keys`-before-`diff_resource` structure exactly, because
it's the same underlying comparison (declared vs. observed) applied to a
different kind of resource.

## Verifying this script and its data

```
python -m py_compile reconcile.py
python reconcile.py desired_state.json cluster_state.json
```

Both commands were run against this solution to produce the output above
verbatim.
