# Exercise: "Done" Rubric Checker

**Session:** 13.6 — Capstone Demo Day & Program Wrap
**Format:** Self-paced, stdlib-only Python — no real project-tracking tool needed.

## The idea

This chapter's whole point is that "done" is a checklist backed by
evidence, not a feeling — a checked box with no evidence is a claim, not
a verified fact. This exercise builds that check: given
`capstone_status.json` — corvus-desk's own M1–M4 rubric status, 10 items
— flag every unchecked item with no diagnosis, every checked item with
no evidence, and every item missing a week reference.

## Files

- `capstone_status.json` — 10 rubric items spanning M1–M4 and the demo,
  each with `checked`, `evidence`, `diagnosis`, and `week` fields.
- `rubric_checker.py` — the script you'll complete. It loads the JSON
  file, runs three independent checks, and prints a full report. Four
  `TODO` functions are left for you; reporting and the CLI entry point
  are done for you.

## Your task

Open `rubric_checker.py` and complete the four `TODO` functions:

1. `find_unchecked_without_diagnosis(rubric)` — flag an unchecked item
   with no diagnosis.
2. `find_checked_without_evidence(rubric)` — flag a checked item with no
   evidence.
3. `find_missing_week_reference(rubric)` — flag an item with `week: null`.
4. `audit_rubric(...)` — a thin combinator assembling all three checks
   into one report.

Once all four are implemented, running:

```
python rubric_checker.py capstone_status.json
```

should print each check's flagged items as three separate sections,
followed by a total flagged-issue count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-13/session-13.6/`](../../solutions/week-13/session-13.6/)
— run the reference script against the same JSON file and confirm your
output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-13-6-capstone-demo-day-and-program-wrap/exercises/solution/README.md`](../../../chapters/session-13-6-capstone-demo-day-and-program-wrap/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile rubric_checker.py
python rubric_checker.py capstone_status.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-section report and a total flagged
count, once your four `TODO`s are implemented — no stack traces.

## This is the last exercise in the program

If you've worked through Weeks 1–13, this is the final piece of hands-on
code in the curriculum. The pattern here — independent checks, a thin
combinator, a reference solution with full reasoning — has been the same
one since Week 1. That consistency was deliberate.
