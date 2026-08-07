# Exercise: Model Registry Auditor

**Session:** 12.1 — The Model Lifecycle, End to End
**Format:** Self-paced, stdlib-only Python — no real registry or serving infrastructure needed.

## The idea

This chapter's whole point is that "it's in production" and "it's a known,
trustworthy artifact" are different claims — atlas-freight's `eta-predictor`
incident cost 6 hours 40 minutes precisely because nothing had ever checked
whether those two claims agreed. This exercise builds that check: given
`model_registry.json` — the system of record for every model promoted past
the experiment stage — and `deployment_log.json` — what's actually serving
traffic right now — flag every place they disagree, plus every production
model that's drifted out of its own re-validation policy.

## Files

- `model_registry.json` — 12 registry entries across atlas-freight's model
  fleet, spanning all six lifecycle stages, each with `model_id`, `stage`,
  `training_run_id` (string or null), `promoted_date`, and
  `last_validated_date`.
- `deployment_log.json` — 8 active deployments, each with `deployment_id`,
  `model_id`, `environment`, and `serving_since`.
- `model_registry_audit.py` — the script you'll complete. It loads both JSON
  files, runs three independent checks, and prints a full report. Four
  `TODO` functions are left for you; reporting and the CLI entry point are
  done for you.

## Your task

Open `model_registry_audit.py` and complete the four `TODO` functions:

1. `find_orphaned_deployments(deployments, registry)` — flag a deployment
   whose `model_id` has no matching registry entry, or whose matching entry
   isn't at the `"production"` stage.
2. `find_stale_champions(registry, as_of_date, max_days_since_validation=90)`
   — flag a production entry whose `last_validated_date` is more than the
   policy threshold before the audit date.
3. `find_missing_lineage(registry)` — flag a production entry with no linked
   `training_run_id`.
4. `audit_fleet(...)` — a thin combinator assembling all three checks into
   one report.

Once all four are implemented, running:

```
python model_registry_audit.py model_registry.json deployment_log.json
```

should print orphaned deployments, stale champions, and missing-lineage
entries as three separate sections, followed by a total flagged-issue count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-12/session-12.1/`](../../solutions/week-12/session-12.1/)
— run the reference script against the same two JSON files and confirm your
output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-12-1-the-model-lifecycle-end-to-end/exercises/solution/README.md`](../../../chapters/session-12-1-the-model-lifecycle-end-to-end/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile model_registry_audit.py
python model_registry_audit.py model_registry.json deployment_log.json
```

The first command should produce no output (syntactically valid). The second
should print the full three-section report and a total issue count, once
your four `TODO`s are implemented — no stack traces.
