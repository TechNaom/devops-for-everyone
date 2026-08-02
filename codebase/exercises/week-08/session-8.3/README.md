# Exercise: Reconciliation Loop Simulator

**Session:** 8.3 — GitOps Principles
**Format:** Self-paced, stdlib-only Python — no cluster, no ArgoCD/Flux install needed.

## The idea

This session's whole point is that a GitOps agent isn't a fancier CI/CD
step — it's a loop, running continuously inside the cluster, that compares
Git's **declared state** against the cluster's **observed state** and takes
action to close the gap on its own, without anyone triggering a deploy.
This exercise has you build the reasoning at the heart of that loop: given
`desired_state.json` (what a GitOps agent reads out of Git — which
deployments should exist, which image version, how many replicas) and
`cluster_state.json` (a snapshot of what's actually running right now),
decide exactly what the agent would do about every difference —
**CREATE**, **UPDATE**, **DELETE**, or leave it alone.

This is Session 7.1's drift detector applied one layer up. 7.1 asked "what
changed, and how dangerous is it" as a report a human reads later. This
asks "what does the agent *do* about it, right now, on its own" — which is
exactly what makes GitOps reconciliation continuous instead of a periodic
manual check.

## Files

- `desired_state.json` — the declared state: four deployments, each with
  an `image` and a `replicas` count, exactly as a GitOps agent would read
  them out of a deploy repository.
- `cluster_state.json` — the observed state: a snapshot of what's actually
  running in the cluster right now, deliberately drifted from
  `desired_state.json` in several different ways.
- `reconcile.py` — the script you'll complete. It loads both files,
  computes a reconciliation plan, and prints a report. Three `TODO`
  functions are left for you to fill in; loading, CLI parsing, and report
  printing are done for you.

## Your task

Open `reconcile.py` and complete the three `TODO` functions:

1. `diff_deployment_names(desired, observed)` — return which deployment
   names need to be created (declared but not running), deleted (running
   but not declared), or are common to both (candidates for an update).
2. `diff_fields(desired_dep, observed_dep)` — for one deployment present
   in both states, return every tracked field (`image`, `replicas`) whose
   value differs.
3. `build_plan(desired, observed)` — combine the two checks above into a
   full reconciliation plan: one action per deployment that actually needs
   one, skipping anything that already matches exactly.

Once all three are implemented, running:

```
python reconcile.py desired_state.json cluster_state.json
```

should print a full CREATE / UPDATE / DELETE plan, with a no-op count for
whatever's already reconciled.

## Sample output (from the reference solution)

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

Every one of those four actions is exactly the kind of thing this
session's push-vs-pull discussion is about: `debug-canary` is a deployment
that exists in the cluster with no corresponding entry in Git at all — in
a pull-based GitOps setup, the agent itself deletes it on the next
reconciliation pass, because the agent was never handed a way to create
resources that don't trace back to a Git commit in the first place.
`answer-svc`'s image drift is exactly the "what was actually serving
production" question this session's AI-infrastructure section raises —
under GitOps, the fix isn't archaeology, it's the agent doing its job on
the very next loop.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-08/session-8.3/`](../../solutions/week-08/session-8.3/)
— run the reference `reconcile.py` against the same two files and confirm
your output matches exactly.

## Verifying it actually runs

```
python -m py_compile reconcile.py
python reconcile.py desired_state.json cluster_state.json
```

The first command should produce no output (syntactically valid). The
second should print the full reconciliation plan above once your three
`TODO`s are implemented — no stack traces.
