# Project README: A Release Pipeline for ferrovia's Whole Portfolio

## Files

- `scenario.md` — ferrovia after the `v14` incident: one model has a better gate on the way, six others
  have an average-only gate or none. Read this first.
- `finetune-portfolio-baseline.json` — the 7 models, with owner, critical subcategories, releases per
  month, today's gate, incidents and share of traffic.
- `finetune-pipeline-worksheet.md` — the file you complete: which models need a critical-aware gate, a
  canary policy for each, a rollback runbook, and rules that still hold with 20 models.
- `finetune-pipeline-solution.md` — one model answer with its full reasoning. Open it after a real attempt.

## The core tension this project is built around

The Core exercise's `finetune_gate.py` gets a policy and decides about one candidate. Here you write the
policy, for seven models that are not alike. Too little gating repeats the nine silent days of `v14`. The
same heavy gate for every model costs time where it protects nobody, and people start to work around it.

## How to work through it

1. Read `scenario.md` in full.
2. Open `finetune-portfolio-baseline.json` and mark, for each model, what a bad release would do to a person.
3. Fill in every `___FILL_ME___` in `finetune-pipeline-worksheet.md`.
4. Compare with `finetune-pipeline-solution.md`. Where you disagree, write down why. That is the learning.

## Verifying the data

```
python -c "import json; d = json.load(open('finetune-portfolio-baseline.json')); print(len(d['models']), 'models loaded')"
```

It prints `7 models loaded`.
