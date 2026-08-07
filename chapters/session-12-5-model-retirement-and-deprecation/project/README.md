# Project README: Designing a Real Deprecation Process for vertex-analytics

## Files

- `scenario.md` — the `vertex-analytics` setup: 12 production models
  across 6 lifecycle pairs, a budget to retire exactly 3 of the 6
  superseded models this year, and the post-incident discipline
  (dependency audit before announcing, not after) this project applies
  prospectively. Read this first.
- `model-portfolio-baseline.json` — the 12 models, their criticality,
  audit status (completed or not, believed vs. audited consumer count),
  and migration soak time.
- `deprecation-plan-worksheet.md` — the file you complete: rank the 6
  superseded models and pick the top 3, explain what disqualifies the
  other 3, design the notice-period and dependency-audit process, work
  through verified decommission and data retention, then generalize into
  rules that would hold for future years.
- `deprecation-plan-solution.md` — full reasoning and a model plan, once
  you've made a genuine attempt at the worksheet.

## The core tension this project is built around

The Core exercise's `deprecation_tracker.py` assumes a deprecation
schedule already exists and checks who's still calling what against it.
This project asks the question one step earlier: **given a fixed
capacity to retire exactly 3 of 6 superseded models this year, which 3,
and what has to happen — audit, notice period, verified decommission,
retention policy — before any of their shutdown dates ever get
announced?** There's no script that answers this; it requires reading
the baseline data for risk signals (criticality, audit completeness,
migration soak time), weighing them against each other, and making a
real trade-off, in writing.

## How to work through it

1. Read `scenario.md` in full for the retirement constraints.
2. Open `model-portfolio-baseline.json` and study all 12 models' data —
   pay attention to which of the 6 superseded models have a completed
   dependency audit and which don't.
3. Fill in every `___FILL_ME___` in `deprecation-plan-worksheet.md` — the
   per-model ranking (Part 1), disqualification reasoning (Part 2), the
   notice-period and audit-timing process (Part 3), verified decommission
   and data retention (Part 4), and the general rules (Part 5).
4. Compare against `deprecation-plan-solution.md` — it's full reasoning,
   not just a ranked list, and the comparison itself (where did your
   reasoning agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -c "import json; d = json.load(open('model-portfolio-baseline.json')); print(len(d['models']), 'models loaded')"
```

This confirms `model-portfolio-baseline.json` is valid JSON with all 12
models present before you start ranking.
