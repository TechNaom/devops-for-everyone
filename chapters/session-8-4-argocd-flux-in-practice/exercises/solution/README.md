# Solution: ArgoCD Sync-Policy Validator

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `check_self_heal_gap(app)` | A reason string or `None` | Flags a `prod` Application running automated sync without `self_heal` — drift (manual or out-of-band changes) sits in the cluster indefinitely instead of being reverted back to match Git. |
| `check_health_check_gap(app)` | A reason string or `None` | Flags any Application running automated sync with no custom health check configured — sync status (`Synced`) and health status (`Healthy`/`Degraded`) are different signals; ArgoCD can report a clean sync while the workload is actually broken. |
| `check_prune_without_sync(app)` | A reason string or `None` | Flags an Application with `prune` enabled but automated sync disabled — prune only takes effect on a sync, so deletions only happen the moment a human manually triggers one, with no automatic warning beforehand. |
| `evaluate_application(app)` | `(risk_level, reasons)` | Runs all three checks. `HIGH_RISK` if the self-heal or health-check gap fires (both are reconciliation-correctness risks); `WARN` if only the prune-without-sync gap fires (a configuration inconsistency, lower severity); `OK` otherwise. |

## Sample input / output

Given this repo's `applications.json` (six Applications spanning dev,
staging, and prod with a deliberate mix of sync-policy combinations):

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

## Why each Application comes out the way it does

- **`web-frontend-dev` — `OK`.** Automated sync, selfHeal, and prune are all
  enabled with a health check configured — this is the fully-hardened
  configuration this chapter's Part 2 describes as the "continuously
  reconciled" guarantee actually held. Nothing to flag.
- **`web-frontend-prod` — `HIGH_RISK` (self-heal gap).** `prod` with
  automated sync but `self_heal: false` means Git-declared state and live
  state can silently diverge the moment anyone (or anything) changes a live
  resource by hand, and nothing will correct it automatically — exactly the
  gap Part 2's incident-response discussion warns about, just in the
  opposite direction: here, the risk isn't selfHeal surprising someone, it's
  the *absence* of selfHeal leaving prod undefended against drift.
- **`model-server-prod` — `HIGH_RISK` (health-check gap).** This Application
  actually has `self_heal: true`, so the self-heal check passes clean — but
  automated sync with `health_check_configured: false` means ArgoCD can
  report `Synced` while the model server is quietly broken (weights failed
  to load, wrong device, whatever), because the default Kubernetes health
  check only verifies replica readiness, not that a model-serving workload
  is actually working. This is the exact scenario Session 8.4's Part 4
  describes as the reason model-serving Applications need a custom health
  check, not the Kubernetes default.
- **`batch-job-staging` — `WARN` (prune-without-sync gap).** `prune: true`
  with `automated_sync: false` is a lower-severity, configuration-shape
  issue rather than a reconciliation-correctness one: it doesn't mean
  anything is currently wrong, but it means deletions will only happen the
  next time someone manually triggers a sync, with no automated warning
  beforehand — worth fixing, not an active risk the way the other two are.
- **`internal-tool-dev` and `payments-api-prod` — `OK`.** `internal-tool-dev`
  is fully manual (no automated sync, no prune, no selfHeal) — a completely
  valid, low-stakes posture for a dev-only internal tool nobody needs
  auto-reconciled. `payments-api-prod` has automated sync, selfHeal, prune,
  and a health check all enabled — the fully-hardened prod configuration,
  same as `web-frontend-dev`'s posture but appropriately applied to prod
  this time.

Notice `check_self_heal_gap` and `check_health_check_gap` are both checked
before `check_prune_without_sync` is weighed into the risk level in
`evaluate_application` — either one on its own is enough to make an
Application `HIGH_RISK`, because both represent a live reconciliation gap
(drift that won't self-correct, or a broken workload that won't be flagged
as unhealthy), while the prune gap is a configuration smell that hasn't
caused a problem yet. Severity, not just presence of a flag, is the point.

## Verifying this script and its data

```
python -m py_compile sync_policy_validator.py
python sync_policy_validator.py applications.json
python -c "import json; json.load(open('applications.json'))"
```

Both commands were run against this solution to produce the output above
verbatim.
