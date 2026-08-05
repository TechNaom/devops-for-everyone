# Project README: DevSecOps Policy Rollout for brightpay

## Files

- `scenario.md` — the `brightpay` setup: `checkout-api` already fixed
  using this session's curated policy, 10 remaining services still
  unmigrated, and a budget for deep SAST/SCA curation on exactly 3 of
  them this quarter, plus an immediate, universal secret-scanning
  rollout. Read this first.
- `service-security-baseline.json` — the 10 remaining services, their PR
  volume, baseline finding counts, whether each handles payments/PII, and
  recent incident history.
- `rollout-worksheet.md` — the file you complete: rank all 10 services and
  pick the top 3 for deep curation, decide what happens to secret scanning
  and the other 7 services, design a security champions staffing plan,
  then generalize into rules that would hold at a larger scale.
- `rollout-solution.md` — full reasoning and a model rollout plan, once
  you've made a genuine attempt at the worksheet.

## The core tension this project is built around

The Core exercise's `gate_check.py` assumes a curated policy already
exists and classifies findings against it for one service. This project
asks the question one step earlier: **given a fixed budget for curating
exactly 3 of 10 services this quarter, which 3, and what happens to
everyone else in the meantime** — and how do you staff the organization so
the other 7 don't quietly become the next `checkout-api`? There's no
script that answers this; it requires reading the baseline data for
criticality and incident signals, weighing them against each other, and
making a real trade-off, in writing.

## How to work through it

1. Read `scenario.md` in full for the rollout constraints.
2. Open `service-security-baseline.json` and study the 10 services' data.
3. Fill in every `___FILL_ME___` in `rollout-worksheet.md` — the
   per-service ranking (Part 1), secret scanning and interim-state
   reasoning (Part 2), the staffing plan (Part 3), and the general rules
   (Part 4).
4. Compare against `rollout-solution.md` — it's full reasoning, not just a
   ranked list, and the comparison itself (where did your reasoning agree
   or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -c "import json; d = json.load(open('service-security-baseline.json')); print(len(d['services']), 'services loaded')"
```

This confirms `service-security-baseline.json` is valid JSON with all 10
services present before you start ranking.
