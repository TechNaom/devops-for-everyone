# Exercise: Freshness and Attribution Auditor

**Session:** 13.4 — Real-World Case Study Day II + Capstone Build Day II
**Format:** Self-paced, stdlib-only Python — no real observability stack or billing system needed.

## The idea

This chapter's whole point is that "the job ran" and "the data is
current" are different claims, and that "mostly attributed" is not
"100% attributed." This exercise builds both checks: given
`freshness_readings.json` — four retrieval indexes — and
`usage_log.json` — eight token-usage rows — flag every stale index,
every index with no freshness data at all, and every usage-log row with
no attributable team.

## Files

- `freshness_readings.json` — 4 indexes, each with a `last_updated`
  timestamp (or `null`) and its own `threshold_hours`.
- `usage_log.json` — 8 usage-log rows, each with a `team` field
  (sometimes blank or `"unknown"`).
- `freshness_and_attribution_auditor.py` — the script you'll complete.
  It loads both JSON files, runs three independent checks, and prints a
  full report. Four `TODO` functions are left for you; reporting and the
  CLI entry point are done for you.

## Your task

Open `freshness_and_attribution_auditor.py` and complete the four
`TODO` functions:

1. `find_stale_indexes(readings, as_of)` — flag an index whose age
   exceeds its own threshold.
2. `find_missing_freshness_data(readings)` — flag an index with no
   recorded `last_updated` at all.
3. `find_unattributed_usage_rows(usage_log)` — flag a row with a blank
   or `"unknown"` team.
4. `audit_platform(...)` — a thin combinator assembling all three checks
   into one report.

Once all four are implemented, running:

```
python freshness_and_attribution_auditor.py freshness_readings.json usage_log.json
```

should print stale indexes, missing freshness data, and unattributed
usage rows as three separate sections, followed by an exact
cost-attribution percentage and a total flagged count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-13/session-13.4/`](../../solutions/week-13/session-13.4/)
— run the reference script against the same two JSON files and confirm
your output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-13-4-real-world-case-study-day-ii-and-capstone-build-day-ii/exercises/solution/README.md`](../../../chapters/session-13-4-real-world-case-study-day-ii-and-capstone-build-day-ii/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile freshness_and_attribution_auditor.py
python freshness_and_attribution_auditor.py freshness_readings.json usage_log.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-section report, an attribution
percentage, and a total flagged count, once your four `TODO`s are
implemented — no stack traces.
