# Project README: Progressive-Delivery Policy for `support-llm-v3`

## Files

- `scenario.md` — the `support-llm-v3` rollout setup and its two example
  situations: a false-positive-prone small sample, and a subtle regression
  hiding inside a traffic subcategory the aggregate metrics never surface.
  Read this first.
- `scenario-a-small-sample.json` / `scenario-b-subcategory-regression.json`
  — `canary_metrics.json`-shaped files for the two scenarios, so you can
  run the existing decider against them directly.
- `ramp_decider.py` — the Core exercise's reference solution, copied here
  so you can run it directly against this project's own data.
- `policy-worksheet.md` — the file you complete: reason through the
  shadow-testing phase, canary steps and thresholds, rollback triggers,
  and general rules that generalize past these two specific scenarios.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python ramp_decider.py scenario-a-small-sample.json
Decision: HOLD
Reasons:
  - sample size 55 is below the minimum 500 needed to trust this step's metrics yet -- hold at current traffic until more data arrives

$ python ramp_decider.py scenario-b-subcategory-regression.json
Decision: PROMOTE
Reasons: sample size adequate; eval score and feedback rate within thresholds -- advance to next traffic step.
```

The whole point of this project: Scenario A's `HOLD` is the *correct*
answer given what the script can see, but it says nothing about how long
to wait or what to do if traffic to that step stays too low to ever clear
the sample-size floor. Scenario B's `PROMOTE` looks completely healthy by
every number `ramp_decider.py` reads — but open
`scenario-b-subcategory-regression.json` and read the
`_segment_breakdown_not_read_by_ramp_decider_py` block: a 3%-of-traffic
subcategory has an eval score of 0.61 against an 0.85 floor, invisible in
the blended 0.92 aggregate number the script actually checks. Designing
the policy that addresses both gaps, in writing, is the task.

## How to work through it

1. Run `ramp_decider.py` yourself against both given JSON files and read
   the output.
2. Read `scenario.md` in full, including the segment breakdown inside
   `scenario-b-subcategory-regression.json`.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — shadow-testing
   phase (Part 1), canary steps and thresholds (Part 2), rollback triggers
   (Part 3), and general rules (Part 4).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   finished table, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile ramp_decider.py
python ramp_decider.py scenario-a-small-sample.json
python ramp_decider.py scenario-b-subcategory-regression.json
python -c "import json; json.load(open('scenario-a-small-sample.json')); json.load(open('scenario-b-subcategory-regression.json'))"
```
