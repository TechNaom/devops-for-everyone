# Project README: Lifecycle Governance Policy for atlas-freight

## Files

- `scenario.md` — the atlas-freight setup: the immediate `eta-predictor` fix
  is in place for new promotions, but the existing 8-model fleet (4 of them
  predating the registry entirely) still needs a governance policy. Read
  this first.
- `model-fleet-baseline.json` — all 8 production models, their business
  criticality, days since last validation, whether they have linked
  lineage, and monthly inference volume.
- `lifecycle-policy-worksheet.md` — the file you complete: a re-validation
  cadence per model (Part 1), a lineage-retrofit priority order (Part 2),
  promotion-gate requirements (Part 3), then general rules that hold as the
  fleet scales (Part 4).
- `lifecycle-policy-solution.md` — full reasoning and a model policy, once
  you've made a genuine attempt at the worksheet.

## The core tension this project is built around

The Core exercise's `model_registry_audit.py` assumes a registry and a
re-validation policy already exist and flags where reality has drifted from
them. This project asks the question one step earlier: **what should the
policy actually say**, given 8 models with very different criticality,
staleness, and traffic — and a 4-person platform team that can't retrofit
lineage onto all 4 legacy models at once. There's no script that answers
this; it requires reading the baseline data for risk signals, weighing them
against each other, and making a real trade-off, in writing.

## How to work through it

1. Read `scenario.md` in full for the governance constraints.
2. Open `model-fleet-baseline.json` and study all 8 models' data.
3. Fill in every `___FILL_ME___` in `lifecycle-policy-worksheet.md`.
4. Compare against `lifecycle-policy-solution.md` — it's full reasoning, not
   just a table, and the comparison itself is the actual learning outcome.

## Verifying the data

```
python3 -c "import json; d = json.load(open('model-fleet-baseline.json')); print(len(d['models']), 'models loaded')"
```

This confirms `model-fleet-baseline.json` is valid JSON with all 8 models
present before you start designing the policy.
