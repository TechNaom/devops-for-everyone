# Lifecycle Policy Worksheet: Governance for atlas-freight's 8-Model Fleet

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `lifecycle-policy-solution.md` once you've made a genuine attempt.

## Part 1 — Re-validation cadence: uniform 90 days, or scaled?

Using `model-fleet-baseline.json` (business criticality, current stage,
days since last validation, whether it has a linked training run, monthly
inference volume), decide whether every model should keep the emergency
90-day cadence, or whether cadence should vary.

| Model | Criticality | Monthly volume | Your re-validation cadence (days) | Why |
|---|---|---|---|---|
| eta-predictor | high | 4,200,000 | ___FILL_ME___ | ___FILL_ME___ |
| route-optimizer | high | 3,800,000 | ___FILL_ME___ | ___FILL_ME___ |
| fraud-risk-scorer | critical | 900,000 | ___FILL_ME___ | ___FILL_ME___ |
| package-damage-detector | medium | 260,000 | ___FILL_ME___ | ___FILL_ME___ |
| customer-churn-model | medium | 150,000 | ___FILL_ME___ | ___FILL_ME___ |
| delay-risk-alerting | high | 2,100,000 | ___FILL_ME___ | ___FILL_ME___ |
| warehouse-slot-predictor | low | 40,000 | ___FILL_ME___ | ___FILL_ME___ |
| legacy-pricing-model | medium | 500,000 | ___FILL_ME___ | ___FILL_ME___ |

1. **State your general rule** for setting cadence from criticality and
   volume together, not just picking numbers per row: ___FILL_ME___
2. **Should a model's current staleness (e.g. `legacy-pricing-model`'s 300
   days) change its future cadence, or just how urgently its backlog gets
   cleared?** ___FILL_ME___

## Part 2 — Retrofit priority for the 4 legacy models

`eta-predictor`, `fraud-risk-scorer`, `warehouse-slot-predictor`, and
`legacy-pricing-model` all predate the registry and have no linked
training run, but are all still serving live production traffic today.
The 4-person platform team cannot retrofit all 4 in one quarter.

1. **Rank the 4 legacy models for retrofit priority this quarter** — which
   gets fixed first, using criticality and volume from Part 1, not just
   raw staleness: ___FILL_ME___
2. **For the models that don't make the cut this quarter, is leaving them
   without lineage for another quarter acceptable?** Under what condition
   does that stop being acceptable and start repeating the eta-predictor
   mistake: ___FILL_ME___
3. **What would you actually need to reconstruct** (dataset version,
   training code, hyperparameters) **for each of the 4 legacy models**, and
   what do you do if some of it genuinely can't be recovered:
   ___FILL_ME___

## Part 3 — Promotion gate requirements

1. **What should the four base gates be** for any model promoted to
   production (registry entry, lineage, eval gate, re-validation cadence)
   — should these be optional for lower-criticality models to move faster,
   or mandatory for everyone regardless of criticality? ___FILL_ME___
2. **Should `critical`-criticality models (like `fraud-risk-scorer`) require
   anything beyond the four base gates?** If so, what, and why doesn't it
   make sense to apply that same extra requirement to every model in the
   fleet: ___FILL_ME___

## Part 4 — General rules, not just this fleet

1. **A rule for re-validation cadence** that would generalize past this
   specific 8-model list, and still make sense once the fleet roughly
   doubles to 16 models: ___FILL_ME___
2. **A rule for retrofit prioritization** that doesn't require redoing this
   ranking by hand every time a new legacy model is discovered:
   ___FILL_ME___
3. **A rule for what the 4-person platform team should NOT do** with the
   models deferred to a future quarter, based on what actually happened to
   eta-predictor the first time around: ___FILL_ME___
