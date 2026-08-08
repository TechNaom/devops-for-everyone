# Solution: "Done" Rubric Checker

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_unchecked_without_diagnosis(rubric)` | list of rubric dicts | An item with `checked: false` and an empty `diagnosis`. |
| `find_checked_without_evidence(rubric)` | list of rubric dicts | An item with `checked: true` and an empty `evidence`. |
| `find_missing_week_reference(rubric)` | list of rubric dicts | An item with `week: null`. |
| `audit_rubric(rubric)` | `{"unchecked_without_diagnosis": [...], "checked_without_evidence": [...], "missing_week_reference": [...]}` | A thin combinator — no logic of its own. |

## Sample output

```
$ python rubric_checker.py capstone_status.json
'Done' rubric audit: corvus-desk

Unchecked items with no diagnosis (2):
============================================================
  [ ] M2 zero out-of-allowlist calls
  [ ] Demo structured and timed

Checked items with no evidence (2):
============================================================
  [x] M1 reproducible from clean state -- no evidence field filled in
  [x] M3 secrets in vault -- no evidence field filled in

Items with no week reference (1):
============================================================
  M4 canary plan documented -- week: null

Audit verdict
============================================================
Total flagged issues: 5
(This capstone is not actually 'done' by this program's standard yet.)
```

## Why each flagged case is flagged, and why the clean ones aren't

- **`M2 zero out-of-allowlist calls`** and **`Demo structured and timed`** are unchecked with no diagnosis — just an empty box, with no note explaining what's actually missing or why. Per Sub-topic 3, this is exactly the gap this program argues against: an unchecked box alone is a to-do item, not useful signal.
- **`M1 reproducible from clean state`** and **`M3 secrets in vault`** are marked checked but have no evidence — a claim with nothing backing it up. This mirrors the "mostly attributed" trap from Session 13.4's M3 material: marking something done without a verifiable trace of *how* it was verified is a weaker claim than it looks.
- **`M4 canary plan documented`** has no week reference at all (`week: null`) — even though it's otherwise checked and has evidence, it's missing the callback to specific program material that Sub-topic 3 argues every rubric item should carry.
- **`M1 recall@5 >= 0.8`**, **`M2 tool-call allowlist enforced`**, **`M3 one real SLO with alert`**, **`M4 eval gate blocks regression`**, and **`M3 cost attribution == 100%`** are all clean: the first four are checked with real evidence and a week reference; the cost-attribution item is unchecked but has a specific, useful diagnosis ("87.5% attributed; batch-job gap traced... fix in progress") rather than an empty box — exactly the standard Sub-topic 3 argues for on an honestly-unfinished item.

## Why this is the whole point of the exercise

- **A checkbox alone (checked or not) carries almost no information.** What matters is whether a checked item has real evidence behind it, and whether an unchecked item has a real diagnosis attached — the checkbox is just a summary of one of those two underlying facts.
- **This script generalizes the "mostly attributed isn't attributed" lesson** from Session 13.4 to an entire capstone status report, not just a cost log — any claim of "done" needs a verifiable trace, not just an assertion.
- **The three checks are independent on purpose**, exactly like every other auditor in this program — no item in this dataset happens to trip more than one check, but the checker doesn't assume that in general, and a real status report could easily have an item that's both unchecked-with-no-diagnosis and missing its week reference at once.

## Verifying this script and its data

```
python -m py_compile rubric_checker.py
python rubric_checker.py capstone_status.json
python -c "import json; json.load(open('capstone_status.json'))"
```

All three commands were run against this solution with no errors.
