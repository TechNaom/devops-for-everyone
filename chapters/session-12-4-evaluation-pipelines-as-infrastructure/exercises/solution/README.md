# Solution: Eval Pipeline Gate

## The functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_failing_suites(suites)` | suites below their own required pass rate | Each suite is compared with its own `min_required_pass_rate`, never with one number for all. |
| `find_stale_golden_sets(suites, as_of, max_age_days=120)` | suites whose examples are too old, with their age | A suite can be stale and pass at the same time. That is why this is a check of its own. |
| `find_uncovered_shipped_features(suites, features, as_of, min_days_before_flagging=30)` | shipped features that no suite covers, past the grace period | Collects everything any suite covers, then looks for what is missing. This is the `north-relay` gap. |
| `run_eval_gate(...)` | all three lists and `BLOCKED` or `PASS` | One finding of any kind is enough to block. |

## Sample output

```
$ python eval_pipeline_gate.py eval_suite_results.json shipped_features.json
Eval Pipeline Gate Report
==========================
As of: 2026-06-01

Failing suites (1):
------------------------------------------------------------
  - sentiment-escalation-routing: pass_rate=0.78 < required=0.85

Stale golden sets (1):
------------------------------------------------------------
  - ticket-triage-classic: last updated 2025-09-01 (273 days old, max allowed 120)

Uncovered shipped features (1):
------------------------------------------------------------
  - long-form-sequence-drafting: shipped 2026-03-16 (77 days live, no suite covers it)

==========================
Gate verdict: BLOCKED
(At least one of: a failing suite, a stale golden set, or an
 uncovered shipped feature. All three are treated as equally
 real blockers -- this is exactly the check north-relay's
 pass-rate-only process never had.)
```

This is the real output of the solution in this folder.

## Why the three findings are three different stories

- **`sentiment-escalation-routing` fails.** Its examples are 12 days old, so the test can be believed: the feature
  is not good enough. Repair the feature.
- **`ticket-triage-classic` passes with 0.91 and is still a finding.** Its examples are 273 days old. The number is
  true about last September and says little about today. Repair the test.
- **`long-form-sequence-drafting` appears in no suite at all.** There is no bad number to look at, because there is
  no number. Only a comparison with the list of shipped features can find it. Write the test.

A gate that looked only at pass rates would have found the first one and missed the other two.

## Why `multi-language-drafting` is not on the list

It has no suite either, but it shipped on 2026-05-20, 12 days before the date of the report. The grace period is
30 days. It goes on the list from 2026-06-20, if nobody has built a set by then. If you got two uncovered
features, your code leaves out the grace period.

## Three designs that look right and are not

- **"All suites pass, so the gate passes."** This is the process `north-relay` had. It can only see what it tests.
- **"Take the average pass rate of all suites."** 0.94, 0.78 and 0.91 give 0.88, which looks fine and hides the one
  feature that fails.
- **"Let the script use today's date."** Then the same data gives another answer tomorrow, and nobody can repeat
  the run. The date is an input, `AS_OF`, for the same reason the golden set has a version.
