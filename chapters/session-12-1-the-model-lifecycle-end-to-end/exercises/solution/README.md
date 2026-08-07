# Solution: Model Registry Auditor

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_orphaned_deployments(deployments, registry)` | list of deployment dicts | A deployment is orphaned if its `model_id` has no matching registry entry at all, OR its matching entry's `stage` isn't `"production"` — something is serving traffic the registry doesn't recognize as a legitimate production model. |
| `find_stale_champions(registry, as_of_date, max_days_since_validation=90)` | list of registry dicts | A production entry with a non-null `last_validated_date` more than `max_days_since_validation` days before `as_of_date`. Production entries with `last_validated_date: null` are deliberately excluded here — that's a lineage/data-quality problem, not a staleness one. |
| `find_missing_lineage(registry)` | list of registry dicts | A production entry with `training_run_id: null` — no reproducible link to the training run that produced it. |
| `audit_fleet(deployments, registry, as_of_date, max_days_since_validation=90)` | `{"orphaned_deployments": [...], "stale_champions": [...], "missing_lineage": [...]}` | A thin combinator — calls the three checks above and assembles their results into one report dict. No independent logic of its own. |

## Sample input / output

Given this repo's `model_registry.json` (12 models across atlas-freight's fleet) and `deployment_log.json` (8 active deployments), run as of the fixed audit date `2026-08-05` with the default 90-day staleness policy:

```
$ python -m py_compile model_registry_audit.py
$ python model_registry_audit.py model_registry.json deployment_log.json
Model registry audit: atlas-freight
As of: 2026-08-05  (staleness policy: 90 days)

Orphaned deployments (2):
============================================================
  [dep-007] model_id=legacy-pricing-model       env=production  serving_since=2025-11-02
  [dep-008] model_id=ghost-model-v9             env=production  serving_since=2026-02-01

Stale champions (3):
============================================================
  [eta-predictor] last_validated=2026-01-05 promoted=2026-01-05
  [fraud-risk-scorer] last_validated=2026-03-01 promoted=2026-03-01
  [customer-churn-model] last_validated=2026-04-20 promoted=2026-04-15

Missing lineage (1):
============================================================
  [fraud-risk-scorer] stage=production  training_run_id=None

Audit verdict
============================================================
Total flagged issues: 6
(Review each flagged item before trusting what's currently in production.)
```

Both commands were run against this solution to produce the output above verbatim.

## Why each flagged case is flagged, and why the clean ones aren't

**Orphaned deployments:**

- **`dep-007` (`legacy-pricing-model`)** — the registry entry exists, but its `stage` is `"deprecated"`, not `"production"`. Something is still actively serving traffic (`serving_since: 2025-11-02`) for a model the registry says was deliberately retired from champion status. Either the deployment was never torn down when the model was deprecated, or the registry was updated without anyone actually rolling back the running service — either way, "the registry" and "what's running" disagree, which is exactly the gap that cost atlas-freight 6 hours 40 minutes during the real eta-predictor incident.
- **`dep-008` (`ghost-model-v9`)** — there is no registry entry at all for `ghost-model-v9`. This is the sharpest version of the problem: something is serving production traffic with zero linked identity, training run, or validation history anywhere in the system of record. If this model regressed tomorrow, there would be nothing to roll back *to* — this is atlas-freight's original `eta_model_v3_FINAL_v2.pkl` problem, reproduced exactly.
- **`dep-001` through `dep-006`** are *not* orphaned — each `model_id` has a matching registry entry whose `stage` is `"production"`. Note that this check says nothing about whether those models are otherwise healthy (`eta-predictor` and `customer-churn-model` are both stale champions, flagged separately) — "not orphaned" only means the deployment and the registry agree about what's supposed to be running.

**Stale champions:**

- **`eta-predictor`** — `last_validated_date: 2026-01-05`, 212 days before the audit date, far past the 90-day threshold. This is the exact model from the chapter's worked incident.
- **`fraud-risk-scorer`** — `last_validated_date: 2026-03-01`, 157 days before the audit date. Also flagged for missing lineage below — a model can fail more than one check at once, and this script deliberately doesn't stop checking after the first hit.
- **`customer-churn-model`** — `last_validated_date: 2026-04-20`, 107 days before the audit date — past the threshold, even though it's less overdue than the other two. The check is a strict day-count comparison, not a severity ranking; all three are equally "flagged," even though a real triage process would likely prioritize `eta-predictor`'s 212 days over `customer-churn-model`'s 107.
- **`route-optimizer`, `package-damage-detector`, `delay-risk-alerting`** are *not* flagged — each was validated within the last 90 days (21, 16, and 6 days respectively, as of the audit date). These are what a healthy production model's registry entry looks like.
- **`warehouse-demand-forecaster`, `driver-eta-classifier`, `legacy-pricing-model`, `old-route-model-v1`, `warehouse-slot-predictor`, `inventory-reorder-model`** are not flagged for staleness at all — none of them is in the `production` stage, and the staleness check only applies to production (champion) models. A staging or experiment model isn't held to the same re-validation cadence, because it isn't the model the business is actually relying on yet.

**Missing lineage:**

- **`fraud-risk-scorer`** — `stage: "production"`, `training_run_id: null`. This is a production model with no linked training run at all: nobody can say what data it was trained on, what its original validation metrics were, or how to reproduce it — the exact condition that turned atlas-freight's real rollback into a 6-hour-40-minute reconstruction project instead of a few-minute promotion.
- Every other production entry (`eta-predictor`, `route-optimizer`, `package-damage-detector`, `customer-churn-model`, `delay-risk-alerting`) has a non-null `training_run_id`, so none of them are flagged here — even `eta-predictor`, despite being flagged as stale, does have a linked training run in this exercise's data (`run-2026-01-05-eta-v4`). Staleness and missing lineage are independent problems; a model can have one, the other, both, or neither.

## Why this is the whole point of the exercise

Three wrong-but-plausible shortcuts a rushed implementation might take, and why each is wrong:

- **"Just check every model_id in the deployment log against the registry — if it exists at all, it's fine."** Wrong: this is exactly what would miss `dep-007`. `legacy-pricing-model` *does* have a registry entry — it's just in the `deprecated` stage, not `production`. A lookup that only checks "does this model_id exist somewhere in the registry" would let a deprecated model quietly keep serving production traffic indefinitely, with the audit reporting a clean bill of health.
- **"Flag every production model with a null last_validated_date as stale — no validation date is the most stale a model can be."** Wrong, and a subtly different failure than it looks: this exercise's data doesn't currently have a production entry with `last_validated_date: null`, but if it did, treating "never validated" as "very stale" conflates two different problems. A production model that was never validated at all is a *worse*, more fundamental gap than one that was validated 91 days ago — arguably it shouldn't have reached production in the first place — and lumping it into the same "stale champions" bucket buries a distinct, more urgent failure mode (a promotion process that let an unvalidated model through) inside a routine re-validation reminder. `find_stale_champions` deliberately skips null dates rather than treating them as maximally stale, because a real audit script should surface "never validated" as its own, separately-labeled category, not silently fold it into staleness.
- **"Only flag missing lineage if `training_run_id` is missing from the dict entirely — that's the real signal of a broken registry entry."** Wrong: this exercise's `training_run_id` field is always present in every entry, set explicitly to `null` when there's no linked training run (see `fraud-risk-scorer`). A check that only looks for a missing dict *key* (e.g. `"training_run_id" not in entry`) would silently pass right over an explicit `null` value, because the key is present — it's just pointing at nothing. Checking `entry["training_run_id"] is None` is the correct, direct test; checking for key absence tests something this dataset never actually does.

## Verifying this script and its data

```
python -m py_compile model_registry_audit.py
python model_registry_audit.py model_registry.json deployment_log.json
python -c "import json; json.load(open('model_registry.json')); json.load(open('deployment_log.json'))"
```

All three commands were run against this solution with no errors.
