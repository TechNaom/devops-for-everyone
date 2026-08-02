# Exercise: Error Budget Calculator & Policy Decider

**Session:** 10.3 — SLOs, SLAs & Error Budgets
**Format:** Self-paced, stdlib-only Python — no monitoring stack or cloud account needed.

## The idea

Session 10.2 gave you the instrumentation to actually *measure* things —
latency, errors, traffic. This chapter turns a measurement target (an SLO)
into the actual arithmetic an SRE conversation runs on: "99.9%
availability" sounds like a vague aspiration, but over a 30-day window it
is *exactly* 43.2 minutes of allowed downtime — a concrete, spendable
number. This exercise has you build the calculator: given an SLO's target
and window, and a real incident history, compute the total budget, how
much of it is already spent, and a mechanical policy verdict — not a
feeling, a lookup.

## Files

- `slo_config.json` — one service's SLO: `slo_target_pct` and
  `window_days`.
- `incident_log.json` — a list of incidents, each with a `start` and `end`
  timestamp, representing periods the service failed to meet its SLI.
- `incident_log_light.json` / `incident_log_moderate.json` /
  `incident_log_severe.json` — three alternate incident logs against the
  same `slo_config.json`, so you can see the verdict move across its full
  range without touching any code.
- `error_budget.py` — the script you'll complete. It loads both files,
  runs the budget math, and prints a full report. Three `TODO` functions
  are left for you; loading, CLI parsing, and report printing are done.

## Your task

Open `error_budget.py` and complete the three `TODO` functions:

1. `compute_total_budget_minutes(slo_config)` — convert the window to
   minutes (`window_days * 24 * 60`), take the allowed-failure fraction
   (`1 - slo_target_pct / 100`), and return the total error budget in
   minutes.
2. `compute_consumed_minutes(incident_log)` — sum the duration of every
   incident in the log, in minutes.
3. `decide_policy(total_budget_minutes, consumed_minutes)` — compute the
   remaining budget (minutes and percentage of the total) and return a
   verdict: `BUDGET_OK - normal release velocity` (>=50% left),
   `BUDGET_LOW - reduce release risk` (20-50% left), or
   `BUDGET_EXHAUSTED - freeze non-critical releases` (below 20% left —
   including negative, i.e. consumption has gone *past* 100% of the
   budget, a real, valid state, not a bug).

Once all three are implemented, running:

```
python error_budget.py slo_config.json incident_log.json
```

should print the full math and a verdict.

## Sample output (from the reference solution)

The given `slo_config.json` sets a 99.9% monthly availability SLO for
`answer-svc` over a 30-day window — 43.2 minutes of error budget, computed
fresh from the arithmetic every run, not hardcoded anywhere:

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
```

A single 35-minute outage from a bad deploy consumes 35 of the month's 43.2
minutes, leaving only 8.2 minutes — 19% of the budget — with most of the
month still to go. That's this chapter's exact worked scenario: the number
alone triggers the freeze, with no argument required. Try the other two
incident logs against the same `slo_config.json` to see the verdict move
across its full range:

```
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

`incident_log_severe.json` has two incidents totaling 50 minutes — *more*
than the entire 43.2-minute budget. The remaining percentage goes negative,
and `decide_policy` still needs to land on `BUDGET_EXHAUSTED` here, not
throw or misbehave — a real team would need to notice this immediately,
not at the end of the month.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-10/session-10.3/`](../../solutions/week-10/session-10.3/)
— run the reference `error_budget.py` against the same files and confirm
your output matches, including the decimal math.

## Verifying it actually runs

```
python -m py_compile error_budget.py
python error_budget.py slo_config.json incident_log.json
python error_budget.py slo_config.json incident_log_light.json
python error_budget.py slo_config.json incident_log_moderate.json
python error_budget.py slo_config.json incident_log_severe.json
```

The first command should produce no output (syntactically valid). The rest
should each print a full report ending in a `Verdict:` line, once your
three `TODO`s are implemented — no stack traces.
