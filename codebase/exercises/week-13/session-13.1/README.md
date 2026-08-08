# Exercise: Scope Brief Validator

**Session:** 13.1 — Capstone Kickoff
**Format:** Self-paced, stdlib-only Python — no real project-management tool needed.

## The idea

This chapter's whole point is that a scope brief only protects a build
session if something actually checks it before the build starts. This
exercise builds that check: given `scope_briefs.json` — four capstone
scope briefs, one clean and three with real, specific problems — flag
every brief with missing required fields, an empty out-of-scope list, or
rubric items that aren't actually checkable.

## Files

- `scope_briefs.json` — four scope briefs: `brief-corvus-desk` (clean,
  modeled on the lesson's own worked brief), `brief-wave9-replay` (a
  direct replay of the chapter's cautionary example), and two subtler
  cases, `brief-glossy-dashboard` and `brief-half-baked`.
- `scope_validator.py` — the script you'll complete. It loads the JSON
  file, runs three independent checks, and prints a full report. Four
  `TODO` functions are left for you; reporting and the CLI entry point
  are done for you.

## Your task

Open `scope_validator.py` and complete the four `TODO` functions:

1. `find_missing_required_fields(briefs)` — flag a brief missing a
   required field, or where a field is present but empty (blank string
   or empty list). `out_of_scope` being an empty list is a separate
   check — only flag a missing `out_of_scope` key here.
2. `find_empty_out_of_scope(briefs)` — flag a brief whose `out_of_scope`
   key is present but set to an empty list.
3. `find_non_numeric_rubric_items(briefs)` — flag rubric items with no
   digit character anywhere.
4. `audit_briefs(...)` — a thin combinator assembling all three checks
   into one report.

Once all four are implemented, running:

```
python scope_validator.py scope_briefs.json
```

should print missing-field briefs, empty-out-of-scope briefs, and
non-numeric rubric items as three separate sections, followed by a total
flagged-brief count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-13/session-13.1/`](../../solutions/week-13/session-13.1/)
— run the reference script against the same JSON file and confirm your
output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-13-1-capstone-kickoff/exercises/solution/README.md`](../../../chapters/session-13-1-capstone-kickoff/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile scope_validator.py
python scope_validator.py scope_briefs.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-section report and a total flagged
count, once your four `TODO`s are implemented — no stack traces.
