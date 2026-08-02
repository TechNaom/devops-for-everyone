# Project README: Sync Policy and Promotion Review for a Model-Serving Platform

## Files

- `scenario.md` — the `answer-model-svc` platform setup, its currently
  copy-pasted sync policy across dev/staging/prod, and the two promotion
  PRs that expose what a sync-policy checker alone can't catch. Read this
  first.
- `current-model-platform-applications.json` — an `applications.json`-shaped
  file for this platform's three Applications, so you can run the existing
  validator against it directly.
- `promotion-app-code-pr.json` / `promotion-model-checkpoint-pr.json` —
  two example promotion pull requests, one ordinary app-layer change, one
  model-checkpoint promotion with a real quality regression and no canary
  testing.
- `sync_policy_validator.py` — the Core exercise's reference solution,
  copied here so you can run it directly against this project's own data.
- `policy-worksheet.md` — the file you complete: design a real sync policy
  per environment, decide how each promotion PR should be reviewed, and
  name the validator's blind spot precisely.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python sync_policy_validator.py current-model-platform-applications.json
ArgoCD Sync-Policy Validator
=============================

answer-model-dev  [dev]  ->  HIGH_RISK
  automated_sync=True  self_heal=True  prune=True  health_check_configured=False
  - automated sync with no health check configured -- ArgoCD can report Synced even if the deployed workload is actually broken

answer-model-staging  [staging]  ->  HIGH_RISK
  automated_sync=True  self_heal=True  prune=True  health_check_configured=False
  - automated sync with no health check configured -- ArgoCD can report Synced even if the deployed workload is actually broken

answer-model-prod  [prod]  ->  HIGH_RISK
  automated_sync=True  self_heal=True  prune=True  health_check_configured=False
  - automated sync with no health check configured -- ArgoCD can report Synced even if the deployed workload is actually broken

Summary
-------
OK: 0   WARN: 0   HIGH_RISK: 3
```

The whole point of this project: all three Applications get flagged for
the exact same reason (missing health check) — a real, worth-fixing issue
— but the validator has absolutely nothing to say about
`promotion-model-checkpoint-pr.json`'s `eval_score_delta: -0.4` and
`canary_tested: false`, because neither of those is a field on a deployed
Application at all. Designing the sync policy and the promotion-review
process that actually accounts for both, in writing, is the task.

## How to work through it

1. Run `sync_policy_validator.py` yourself against
   `current-model-platform-applications.json` and read the output.
2. Read `scenario.md` in full, including both promotion PR files.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — sync policy
   per environment (Part 1), promotion-PR review requirements (Part 2),
   and the validator's blind spots (Part 3).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile sync_policy_validator.py
python sync_policy_validator.py current-model-platform-applications.json
python -c "import json; json.load(open('current-model-platform-applications.json')); json.load(open('promotion-app-code-pr.json')); json.load(open('promotion-model-checkpoint-pr.json'))"
```
