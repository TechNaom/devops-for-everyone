# Project README: SLIs, SLOs &amp; an Error-Budget Policy for `docs-assistant`

## Files

- `scenario.md` — the `docs-assistant` setup: two existing SLOs
  (availability and groundedness), the incident history for both, and why
  the Core exercise's single-SLI calculator can't combine them into one
  policy decision on its own. Read this first.
- `availability_slo.json` / `incident_availability.json` — the
  availability SLO and its one incident this window.
- `quality_slo.json` / `incident_quality.json` — the groundedness SLO and
  its two incidents this window.
- `error_budget.py` — the Core exercise's reference solution, copied here
  so you can run it directly against this project's own data (it's
  SLI-agnostic — the same script computes both budgets).
- `policy-worksheet.md` — the file you complete: design the SLI/SLO set
  (including a second quality-based SLI you propose yourself), set
  error-budget policy thresholds and consequences, and decide what should
  actually happen given this month's real, mixed incident history.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python error_budget.py availability_slo.json incident_availability.json
...
Remaining budget: 18.20 minutes (42.1% of total budget)

Verdict: BUDGET_LOW - reduce release risk

$ python error_budget.py quality_slo.json incident_quality.json
...
Remaining budget: 126.00 minutes (9.7% of total budget)

Verdict: BUDGET_EXHAUSTED - freeze non-critical releases
```

The whole point of this project: run each SLO on its own and you get two
different, individually correct verdicts — `BUDGET_LOW` for availability,
`BUDGET_EXHAUSTED` for groundedness. Nothing about `error_budget.py`
combines them into one release decision for `docs-assistant`. A team that
only checks availability this month sees a real-but-moderate warning and
might ship a risky change anyway, never noticing the quality budget for
the same window is nearly gone. Designing the policy that closes that
gap, in writing, is the task.

## How to work through it

1. Run `error_budget.py` yourself against both SLO/incident-log pairs and
   read the output.
2. Read `scenario.md` in full.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — the SLI/SLO
   design (Part 1), the policy thresholds and consequences (Part 2), and
   this month's actual decision (Part 3).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile error_budget.py
python error_budget.py availability_slo.json incident_availability.json
python error_budget.py quality_slo.json incident_quality.json
python -c "import json; [json.load(open(f)) for f in ['availability_slo.json','incident_availability.json','quality_slo.json','incident_quality.json']]"
```
