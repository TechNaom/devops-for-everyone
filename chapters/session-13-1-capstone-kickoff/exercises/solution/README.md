# Solution: Scope Brief Validator

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_missing_required_fields(briefs)` | list of `{"brief_id", "missing"}` | A brief with a required field entirely missing, OR present but empty (blank string / empty list). `out_of_scope` being an empty *list* is excluded here — that's its own check — but a missing `out_of_scope` *key* still counts. |
| `find_empty_out_of_scope(briefs)` | list of brief dicts | A brief whose `out_of_scope` key is present but set to `[]` — nobody made a cut decision. |
| `find_non_numeric_rubric_items(briefs)` | list of `{"brief_id", "items"}` | Rubric strings with no digit character anywhere — a checkable acceptance bar needs a number, not an adjective. |
| `audit_briefs(briefs)` | `{"missing_fields": [...], "empty_out_of_scope": [...], "non_numeric_rubric": [...]}` | A thin combinator — no logic of its own. |

## Sample output

```
$ python scope_validator.py scope_briefs.json
Scope brief audit: devops-for-everyone capstone week

Briefs with missing/blank required fields (2):
============================================================
  [brief-glossy-dashboard] missing: milestones
  [brief-half-baked] missing: problem_statement

Briefs with an EMPTY out-of-scope list (2):
============================================================
  [brief-wave9-replay] out_of_scope=[] -- no cut decision made
  [brief-half-baked] out_of_scope=[] -- no cut decision made

Briefs with non-numeric ('feeling') rubric items (2):
============================================================
  [brief-wave9-replay] "retrieval feels good"
  [brief-wave9-replay] "fine-tuning works well"
  [brief-wave9-replay] "demo looks impressive"
  [brief-half-baked] "it works"

Audit verdict
============================================================
Total flagged briefs (across all checks): 6
(Fix every flagged brief before starting a build session against it.)
```

## Why each flagged case is flagged, and why the clean one isn't

- **`brief-corvus-desk`** is flagged nowhere. Every required field is present and non-empty, `out_of_scope` has four named cuts, and every rubric item has a number attached (`0.8`, `10`, `1`, `100%`) tied to a fixed test set.
- **`brief-wave9-replay`** — a direct replay of the chapter's own worst-case cohort. `out_of_scope: []` means no cut decision was ever made (flagged), and every rubric item ("retrieval feels good", "fine-tuning works well", "demo looks impressive") is an adjective with no attached number (flagged three separate times — this brief fails the rubric check on every item it has).
- **`brief-glossy-dashboard`** looks solid at a glance — a real problem statement, real users, real cuts, numeric rubric items — but `milestones: []`. An empty milestone list means there's no way to check progress partway through a build; it's flagged under missing/blank required fields even though the *key* is present, because an empty list is exactly as unusable as a missing one.
- **`brief-half-baked`** fails on every check at once: `problem_statement` is blank (missing fields), `out_of_scope` is empty (no cuts), and its one rubric item, `"it works"`, has no number in it at all (non-numeric rubric). This is what a brief looks like when nobody spent the ten minutes Sub-topic 1 argues for.

## Why this is the whole point of the exercise

- **A brief can look complete and still be broken.** `brief-glossy-dashboard` has good prose everywhere and still fails, because a milestone list of `[]` silently removes the ability to check progress — the validator catches what a skim-read would miss.
- **"Non-empty" isn't the same test as "no digit."** Don't check `if item:` for the rubric — a non-empty string like `"it works"` is still not checkable. The digit check is deliberately stricter than an emptiness check.
- **The three checks are independent on purpose**, exactly like Session 12.1's registry auditor — `brief-half-baked` trips all three, and the report doesn't stop after the first hit.

## Verifying this script and its data

```
python -m py_compile scope_validator.py
python scope_validator.py scope_briefs.json
python -c "import json; json.load(open('scope_briefs.json'))"
```

All three commands were run against this solution with no errors.
