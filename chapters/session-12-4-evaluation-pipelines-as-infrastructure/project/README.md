# Project README: Eval Infrastructure for All of north-relay

## Files

- `scenario.md` — north-relay after the long-form incident: 8 AI features, 4 of them without a golden set, and room for 3
  new ones this quarter. Read this first.
- `eval-coverage-baseline.json` — the 8 features: when they shipped, the age and score of their sets, releases, use and
  what goes wrong when they fail.
- `rollout-worksheet.md` — the file you complete.
- `rollout-solution.md` — one model plan with its full reasoning. Open it after a real attempt.

## The core tension this project is built around

The Core exercise's `eval_pipeline_gate.py` finds the gaps. This project asks the next question: **you can close three of
them, so which three, and what protects the rest?** A second question hides behind it: how do you switch on a
strict gate without stopping the whole company?

## How to work through it

1. Read `scenario.md` in full.
2. Open `eval-coverage-baseline.json`. Work out the age of each set on 2026-06-01, and on 2026-07-01.
3. Fill in every `___FILL_ME___` in `rollout-worksheet.md`.
4. Compare with `rollout-solution.md`, and write down where you disagree and why.

## Verifying the data

```
python -c "import json; d = json.load(open('eval-coverage-baseline.json')); print(len(d['features']), 'features loaded')"
```

It prints `8 features loaded`.
