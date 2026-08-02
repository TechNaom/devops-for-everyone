# Project README: Promotion Gates for a Model-Serving Release Pipeline

## Files

- `scenario.md` — the `answer-svc` release pipeline setup and its six
  example releases, including the two the Core exercise's checker gets
  wrong. Read this first.
- `release-2-model-regression-prod.json` /
  `release-6-model-regression-staging.json` — `pipeline_result.json`-shaped
  files for the two releases with a real quality regression, so you can
  run the existing checker against them directly.
- `release_policy.json` — the same three-environment policy from the Core
  exercise, unmodified.
- `release_gate.py` — the Core exercise's reference solution, copied here
  so you can run it directly against this project's own data.
- `policy-worksheet.md` — the file you complete: decide each of the six
  releases, then generalize into rules that would hold for releases you
  haven't seen yet.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python release_gate.py release-2-model-regression-prod.json release_policy.json prod 2026-08-04T10:00:00Z
Decision: NEEDS_APPROVAL
Reasons:
  - this environment requires a human approval before release

$ python release_gate.py release-6-model-regression-staging.json release_policy.json staging 2026-08-04T10:00:00Z
Decision: ALLOW
Reasons: all quality gates and deploy-window checks passed.
```

The whole point of this project: both of these releases carry a real
`eval_score_delta` regression that never appears anywhere in either
command's output, because `release_gate.py` was built to check tests,
coverage, and scan status — nothing about model output quality. Release 2
gets the same `NEEDS_APPROVAL` verdict a completely safe app-layer fix
would get; release 6 sails through `staging` as a plain `ALLOW`. Designing
the policy that fixes that gap, in writing, is the task.

## How to work through it

1. Run `release_gate.py` yourself against both given JSON files and read
   the output.
2. Read `scenario.md` in full, including all six releases in the table.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — both the
   per-release table (Part 1) and the general rules (Parts 2–3).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile release_gate.py
python release_gate.py release-2-model-regression-prod.json release_policy.json prod 2026-08-04T10:00:00Z
python release_gate.py release-6-model-regression-staging.json release_policy.json staging 2026-08-04T10:00:00Z
python -c "import json; json.load(open('release-2-model-regression-prod.json')); json.load(open('release-6-model-regression-staging.json')); json.load(open('release_policy.json'))"
```
