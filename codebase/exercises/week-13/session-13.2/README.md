# Exercise: Incident Statement Classifier

**Session:** 13.2 — Real-World Case Study Day I
**Format:** Self-paced, stdlib-only Python — no real postmortem tool needed.

## The idea

This chapter's whole point is that "root cause" gets misused constantly
— for a trigger, for a symptom, for a contributing factor — unless
something actually checks the label against the claim. This exercise
builds that check: given `candidate_statements.json` — eight claims from
different trainees reviewing halcyon-retail's flash-sale autoscaling
incident — flag every unsupported claim, every trigger-only "root
cause," and every symptom or contributing factor mislabeled as the root
cause.

## Files

- `candidate_statements.json` — eight statements, each with a claim, a
  self-assigned label (`root_cause` or `contributing_factor`), and an
  evidence field (sometimes blank).
- `incident_classifier.py` — the script you'll complete. It loads the
  JSON file, runs three independent checks, and prints a full report.
  Four `TODO` functions are left for you; reporting and the CLI entry
  point are done for you.

## Your task

Open `incident_classifier.py` and complete the four `TODO` functions:

1. `find_missing_evidence(statements)` — flag any statement with a blank
   `evidence` field, regardless of label.
2. `find_trigger_only_root_causes(statements)` — flag a `root_cause`
   claim that mentions a trigger phrase but names no actual mechanism.
3. `find_mislabeled_contributing_or_symptom(statements)` — flag a
   `root_cause` claim that's actually describing a symptom or
   contributing factor.
4. `audit_statements(...)` — a thin combinator assembling all three
   checks into one report.

Once all four are implemented, running:

```
python incident_classifier.py candidate_statements.json
```

should print missing-evidence statements, trigger-only root causes, and
mislabeled contributing factors/symptoms as three separate sections,
followed by a total flagged count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-13/session-13.2/`](../../solutions/week-13/session-13.2/)
— run the reference script against the same JSON file and confirm your
output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-13-2-real-world-case-study-day-i/exercises/solution/README.md`](../../../chapters/session-13-2-real-world-case-study-day-i/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile incident_classifier.py
python incident_classifier.py candidate_statements.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-section report and a total flagged
count, once your four `TODO`s are implemented — no stack traces.
