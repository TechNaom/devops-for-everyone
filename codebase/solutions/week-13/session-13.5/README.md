# Solution: Mock-Interview Self-Scorer

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_missing_number(answers)` | list of answer dicts | An answer with no digit character anywhere in its text. |
| `find_missing_tradeoff_language(answers)` | list of answer dicts | An answer containing none of `TRADEOFF_KEYWORDS` ("instead of", "rather than", "versus", "trade-off", "not just"). |
| `find_missing_failure_mode(answers)` | list of answer dicts | An answer containing none of `FAILURE_KEYWORDS` (crash, outage, incident, cascading, oom, injection, breaks, failure). |
| `score_answers(answers)` | `{"missing_number": [...], "missing_tradeoff_language": [...], "missing_failure_mode": [...]}` | A thin combinator — no logic of its own. |

## Sample output

```
$ python answer_scorer.py mock_answers.json
Mock-interview self-score: self-review

Answers with no concrete number (3):
============================================================
  [a2/q-reproducibility] "We'd use Terraform and GitOps to keep things consistent and avoid problems."
  [a4/q-tool-enforcement] "The gateway blocks any disallowed tool call before it executes, rather than trusting the prompt alone, so an injection attempt can't cause an unauthorized action."
  [a5/q-freshness-slo] "Good monitoring helps a lot."

Answers with no named trade-off (2):
============================================================
  [a2/q-reproducibility] "We'd use Terraform and GitOps to keep things consistent and avoid problems."
  [a5/q-freshness-slo] "Good monitoring helps a lot."

Answers with no named failure mode (3):
============================================================
  [a2/q-reproducibility] "We'd use Terraform and GitOps to keep things consistent and avoid problems."
  [a3/q-cost-attribution] "Our attribution rate needs to be 100%, not just mostly done, because unattributed batch job requests instead of per-user tokens would create a blind spot."
  [a5/q-freshness-slo] "Good monitoring helps a lot."

Self-score verdict
============================================================
Total flagged gaps (across all checks): 8
```

## Why each flagged case is flagged, and why the clean ones aren't

- **`a1`** (autoscaling) is clean on all three checks: it names an 80% threshold (number), explicitly says "instead of CPU" (trade-off), and cites a cascading OOM crash referencing a real incident (failure mode). This is the answer shape Sub-topic 4 argues for.
- **`a2`** (reproducibility) fails all three checks — it's a generic, qualitative claim ("keep things consistent and avoid problems") with no number, no named alternative, and no concrete failure mode described. This is exactly the shape of answer that reads as memorized-checklist rather than lived experience.
- **`a3`** (cost attribution) passes the number and trade-off checks (100%, "instead of," "not just") but fails the failure-mode check — "blind spot" is a real consequence but isn't in `FAILURE_KEYWORDS`, illustrating that even a strong answer can miss one of the three elements.
- **`a4`** (tool enforcement) passes trade-off and failure-mode checks but fails the number check — a genuinely strong explanation of the mechanism, but with no concrete number (e.g. "zero out-of-allowlist calls across 10 scenarios") to anchor it.
- **`a5`** (freshness SLO) fails all three — "good monitoring helps a lot" is the most generic possible answer to a question this program is built to have a specific, numeric answer to.

## Why this is the whole point of the exercise

- **A gap doesn't mean the answer is factually wrong** — it means the answer hasn't yet reached the specificity this program's own worked incidents model. `a2` and `a4` aren't incorrect, they're underspecified.
- **The three checks are independent on purpose**, exactly like every other auditor in this program — `a2` and `a5` trip all three at once, while `a3` and `a4` each trip only one, showing that these are genuinely separate dimensions of a strong answer, not one thing measured three ways.
- **Keyword matching is a rough proxy, not a real grader.** This script can't tell whether a cited number is actually correct or a named trade-off is actually well-reasoned — it can only tell you whether the *shape* of a strong answer is present. The real grading happens when you compare your answer against this session's `interview-questions.html` strong-answer examples.

## Verifying this script and its data

```
python -m py_compile answer_scorer.py
python answer_scorer.py mock_answers.json
python -c "import json; json.load(open('mock_answers.json'))"
```

All three commands were run against this solution with no errors.
