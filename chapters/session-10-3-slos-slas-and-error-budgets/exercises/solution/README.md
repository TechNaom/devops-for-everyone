# Solution: Error Budget Calculator & Policy Decider

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `compute_total_budget_minutes(slo_config)` | Total error budget for the window, in minutes | `window_days * 24 * 60` gives the window in minutes; `1 - slo_target_pct / 100` gives the allowed-failure fraction; multiplying the two gives the budget. A 99.9% SLO over 30 days: `43200 * 0.001 = 43.2` minutes. |
| `compute_consumed_minutes(incident_log)` | Total minutes consumed across every incident | For each incident, parse `start` and `end`, take the timedelta, convert to minutes with `.total_seconds() / 60`, and sum across the whole list. |
| `decide_policy(total_budget_minutes, consumed_minutes)` | `(verdict, remaining_minutes, remaining_pct)` | `remaining_minutes = total - consumed`; `remaining_pct = remaining / total * 100` (can go negative if consumption exceeds the whole budget). The verdict is a threshold lookup on `remaining_pct`: `< 20` is `BUDGET_EXHAUSTED` (this also covers negative — already overspent), `< 50` is `BUDGET_LOW`, otherwise `BUDGET_OK`. |

## Sample input / output

Given this repo's `slo_config.json` — `answer-svc`, a 99.9% monthly
availability SLO over a 30-day window — the same SLO produces three very
different verdicts depending purely on what the incident log says actually
happened that month:

```
$ python error_budget.py slo_config.json incident_log.json
Error Budget Report
====================
Service:        answer-svc
SLO:            99.9% over a 30-day window (monthly availability)

The math:
  window minutes    = 30 days * 24 * 60 = 43200 minutes
  allowed failure   = 1 - 99.9/100 = 0.001
  total budget      = 43200 * 0.001 = 43.20 minutes

Incidents in this window: 1
  - INC-1042: 35.0 min -- bad deploy caused elevated 5xx errors on the checkout path
Total consumed:  35.00 minutes

Remaining budget: 8.20 minutes (19.0% of total budget)

Verdict: BUDGET_EXHAUSTED - freeze non-critical releases

$ python error_budget.py slo_config.json incident_log_light.json
...
Total consumed:  3.00 minutes

Remaining budget: 40.20 minutes (93.1% of total budget)

Verdict: BUDGET_OK - normal release velocity

$ python error_budget.py slo_config.json incident_log_moderate.json
...
Total consumed:  22.00 minutes

Remaining budget: 21.20 minutes (49.1% of total budget)

Verdict: BUDGET_LOW - reduce release risk

$ python error_budget.py slo_config.json incident_log_severe.json
...
Total consumed:  50.00 minutes

Remaining budget: -6.80 minutes (-15.7% of total budget)

Verdict: BUDGET_EXHAUSTED - freeze non-critical releases
```

## Why each verdict comes out the way it does

- **`incident_log.json` (one 35-minute outage) — `BUDGET_EXHAUSTED`.**
  43.2 minutes of total budget minus 35 consumed leaves 8.2 minutes — about
  19% of the budget — with most of the 30-day window still ahead. This is
  the lesson's worked scenario exactly: a single bad deploy early in the
  month doesn't consume the entire budget outright, but it leaves too
  little room to safely absorb another mistake, which is precisely why a
  real team in this position freezes non-critical releases for the rest of
  the window rather than waiting for the budget to hit zero before
  reacting.
- **`incident_log_light.json` (one 3-minute blip) — `BUDGET_OK`.** 40.2 of
  43.2 minutes remain — over 93% of the budget untouched. This is the
  "green light" half of the error-budget concept: a team sitting on this
  much unused budget has actual, quantified room to ship faster or take on
  more risk this month, not just permission to relax.
- **`incident_log_moderate.json` (one 22-minute elevated-latency period) —
  `BUDGET_LOW`.** 21.2 of 43.2 minutes remain — just under half the
  budget, with real risk still on the table but not yet at the freeze
  threshold. This tier is the policy's middle ground: not a crisis, but a
  concrete signal to reduce release risk before the budget slides under
  20% and hits `BUDGET_EXHAUSTED`.
- **`incident_log_severe.json` (two incidents totaling 50 minutes) —
  `BUDGET_EXHAUSTED`.** 50 minutes consumed against a 43.2-minute budget is
  *more than the whole budget* — `remaining_pct` goes negative (`-15.7%`).
  `decide_policy`'s `< 20` check catches this the same way it catches
  "19% remaining," because both states call for the same immediate action
  (freeze non-critical releases) — the report's `remaining_pct` and
  `remaining_minutes` fields still show the negative number explicitly, so
  nobody reading the report mistakes "already overspent" for "merely low."

Notice `check_quality_gates`-style ordering discipline applies here too:
`decide_policy` computes `remaining_pct` once and does a single ordered
threshold lookup, rather than three independent `if` statements that could
theoretically all fire — order encodes the policy's actual thresholds, not
just a stylistic preference.

## Verifying this script and its data

```
python -m py_compile error_budget.py
python error_budget.py slo_config.json incident_log.json
python error_budget.py slo_config.json incident_log_light.json
python error_budget.py slo_config.json incident_log_moderate.json
python error_budget.py slo_config.json incident_log_severe.json
```

All commands were run against this solution to produce the output above
verbatim — the arithmetic was independently recomputed by hand
(43200 x 0.001 = 43.2; 43.2 - 35 = 8.2; 8.2 / 43.2 x 100 ~= 18.98%, which
`main()`'s one-decimal rounding prints as 19.0%) and matches the script's
output exactly.
