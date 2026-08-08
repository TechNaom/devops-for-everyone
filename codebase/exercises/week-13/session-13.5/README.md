# Exercise: Mock-Interview Self-Scorer

**Session:** 13.5 — Mock Technical & System-Design Interviews (AI Architect Track)
**Format:** Self-paced, stdlib-only Python — no real grading model or interview platform needed.

## The idea

This chapter's whole point is that specificity — a real number, a named
trade-off, a named failure mode — is what separates a strong interview
answer from a merely correct or generic one. This exercise builds that
check: given `mock_answers.json` — five written answers to
mock-interview-style questions — flag every answer missing a number, a
named trade-off, or a named failure mode.

## Files

- `mock_answers.json` — 5 answers, one fully strong, four with real,
  specific gaps.
- `answer_scorer.py` — the script you'll complete. It loads the JSON
  file, runs three independent checks, and prints a full report. Four
  `TODO` functions are left for you; reporting and the CLI entry point
  are done for you.

## Your task

Open `answer_scorer.py` and complete the four `TODO` functions:

1. `find_missing_number(answers)` — flag an answer with no digit
   character anywhere.
2. `find_missing_tradeoff_language(answers)` — flag an answer with no
   trade-off keyword.
3. `find_missing_failure_mode(answers)` — flag an answer with no
   failure-mode keyword.
4. `score_answers(...)` — a thin combinator assembling all three checks
   into one report.

Once all four are implemented, running:

```
python answer_scorer.py mock_answers.json
```

should print each check's flagged answers as three separate sections,
followed by a total flagged-gap count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-13/session-13.5/`](../../solutions/week-13/session-13.5/)
— run the reference script against the same JSON file and confirm your
output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-13-5-mock-technical-and-system-design-interviews/exercises/solution/README.md`](../../../chapters/session-13-5-mock-technical-and-system-design-interviews/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile answer_scorer.py
python answer_scorer.py mock_answers.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-section report and a total flagged
count, once your four `TODO`s are implemented — no stack traces.
