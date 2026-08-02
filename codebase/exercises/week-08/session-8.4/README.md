# Exercise: ArgoCD Sync-Policy Validator

**Session:** 8.4 — ArgoCD / Flux in Practice
**Format:** Self-paced, stdlib-only Python — no real ArgoCD install, cluster, or cloud account needed.

## The idea

This chapter's whole point is that a sync policy that's technically valid
YAML and a sync policy that's actually *safe* to run in a given environment
are two different things — the same way Session 8.1 separated "CI passed"
from "safe to release." This exercise has you build a small validator that
takes a list of ArgoCD-style Application summaries (`applications.json`) and
flags risky sync-policy configurations against three policy rules, printing
a clear per-Application risk report.

## Files

- `applications.json` — six Application summaries, each with
  `target_environment`, `automated_sync`, `self_heal`, `prune`, and
  `health_check_configured`. This is a simplified stand-in for the fields
  that actually matter out of a real ArgoCD `Application` manifest's
  `spec.syncPolicy` block (Session 8.4, Part 1 and Part 2).
- `sync_policy_validator.py` — the script you'll complete. It loads the
  file, applies three policy checks per Application, and prints a report.
  Three `TODO` functions are left for you to fill in; loading, combining the
  checks, and report printing are done for you.

## Your task

Open `sync_policy_validator.py` and complete the three `TODO` functions:

1. `check_self_heal_gap(app)` — return a reason string if this is a `prod`
   Application running automated sync *without* `self_heal` enabled (drift
   won't be reverted to match Git), or `None` if it's fine.
2. `check_health_check_gap(app)` — return a reason string if this Application
   runs automated sync with *no* custom health check configured (sync status
   and health status are different signals — Session 8.4, Part 3), or `None`
   if it's fine.
3. `check_prune_without_sync(app)` — return a reason string if `prune` is
   enabled but automated sync is *not* (deletions only happen on a manually
   triggered sync, with no automatic warning), or `None` if it's fine.

Once all three are implemented, running:

```
python sync_policy_validator.py applications.json
```

should print a full risk report for all six Applications, plus a summary
count of OK / WARN / HIGH_RISK.

## Sample output (from the reference solution)

```
$ python sync_policy_validator.py applications.json
ArgoCD Sync-Policy Validator
=============================

web-frontend-dev  [dev]  ->  OK
  automated_sync=True  self_heal=True  prune=True  health_check_configured=True
  - no risky configuration flagged

web-frontend-prod  [prod]  ->  HIGH_RISK
  automated_sync=True  self_heal=False  prune=True  health_check_configured=True
  - prod Application has automated sync without selfHeal enabled -- manual/out-of-band cluster changes won't be reverted to match Git

model-server-prod  [prod]  ->  HIGH_RISK
  automated_sync=True  self_heal=True  prune=False  health_check_configured=False
  - automated sync with no health check configured -- ArgoCD can report Synced even if the deployed workload is actually broken

batch-job-staging  [staging]  ->  WARN
  automated_sync=False  self_heal=False  prune=True  health_check_configured=False
  - prune enabled without automated sync -- deletions will only happen when a human manually triggers a sync, with no automatic warning first

internal-tool-dev  [dev]  ->  OK
  automated_sync=False  self_heal=False  prune=False  health_check_configured=False
  - no risky configuration flagged

payments-api-prod  [prod]  ->  OK
  automated_sync=True  self_heal=True  prune=True  health_check_configured=True
  - no risky configuration flagged

Summary
-------
OK: 3   WARN: 1   HIGH_RISK: 2
```

Notice `model-server-prod` gets flagged `HIGH_RISK` for the health-check
gap even though it has `self_heal: true` — a policy that only checked
`self_heal` would call this Application fine, and it isn't: exactly the
model-serving health-check blind spot Session 8.4's Part 4 describes, where
"the pod is Running" doesn't mean "the model actually loaded and is
responding correctly."

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-08/session-8.4/`](../../solutions/week-08/session-8.4/)
— run the reference `sync_policy_validator.py` against the same
`applications.json` and confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile sync_policy_validator.py
python sync_policy_validator.py applications.json
```

The first command should produce no output (syntactically valid). The
second should print a full report for all six Applications, once your
three `TODO`s are implemented — no stack traces.
