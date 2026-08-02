# Scenario: Promotion Gates for a Model-Serving Release Pipeline

A platform team runs one release pipeline for `answer-svc`, a model-serving
API, through three environments: `dev`, `staging`, `prod` — the same
`release_policy.json` shape from the Core exercise. Two very different
kinds of change flow through that one pipeline:

- **App-layer changes** — the request-routing logic, the caching layer,
  logging, the API wrapper around the model. Ordinary code; ordinary CI
  tests genuinely cover its correctness.
- **Model-artifact changes** — a new fine-tuned checkpoint, or a changed
  prompt-and-model combination that materially changes output behavior.

The Core exercise's `release_gate.py` only ever looks at three fields:
`tests_passed`, `coverage_pct`, and `security_scan`. That's exactly enough
to gate an app-layer change safely. It is **not** enough to gate a
model-artifact change safely — and this scenario's six releases are built
to make that gap concrete, not theoretical.

## The six releases

| # | Change | Type | tests_passed | coverage_pct | security_scan | eval_score_delta | is_canary_tested | Target / time |
|---|---|---|---|---|---|---|---|---|
| 1 | Fix a routing bug in the API wrapper | app | true | 91% | clean | n/a | n/a | prod, Tue 10:00 UTC |
| 2 | Promote a new fine-tuned checkpoint | model | true | 88% | clean | **-0.6%** | false | prod, Tue 10:00 UTC |
| 3 | Promote a checkpoint that improved eval | model | true | 90% | clean | +1.2% | false | prod, Tue 10:00 UTC |
| 4 | Hot-patch a checkpoint fixing a harmful-output bug | model | true | 86% | clean | **-2.1%** | false | prod, Wed 15:00 UTC (urgent) |
| 5 | Logging-only change, no behavior change | app | true | 93% | clean | n/a | n/a | prod, Thu 11:00 UTC |
| 6 | Promote a checkpoint straight to staging first | model | true | 78% | clean | **-0.3%** | false | staging, Tue 10:00 UTC |

`eval_score_delta` is the change in an automated quality score against a
held-out benchmark, comparing the candidate model to whatever's currently
serving — negative means the candidate is worse. `is_canary_tested` records
whether the candidate has already run against a small slice of real
production traffic before this promotion request. Neither field exists
anywhere in `release_gate.py`'s three quality-gate checks.

## What the Core exercise's checker actually does with these

Run `release_gate.py` from this project folder against releases 2 and 6 —
the two most concerning rows in the table — using the given
`release-2-model-regression-prod.json` and
`release-6-model-regression-staging.json` (each is a `pipeline_result.json`
containing only the three fields the checker understands):

```
python release_gate.py release-2-model-regression-prod.json release_policy.json prod 2026-08-04T10:00:00Z
python release_gate.py release-6-model-regression-staging.json release_policy.json staging 2026-08-04T10:00:00Z
```

Release 2 comes back `NEEDS_APPROVAL` — the same verdict a completely safe
app-layer change like release 1 would get, despite carrying a real quality
regression (`eval_score_delta: -0.6%`) the checker never looked at. Release
6 comes back `ALLOW` outright — `staging`'s policy has no manual-approval
requirement at all, so a regressed model checkpoint sails straight through
with nothing distinguishing it from a routine, safe app deploy.

Neither result is a bug in `release_gate.py`. The checker is doing exactly
what it was built to do — check tests, coverage, and scan status. The gap
is that nobody has yet designed the policy for the fields it was never
built to check.

## Core path vs. Pro path in this session

The Core-path takeaway: CI produces a verdict and an artifact; CD decides
whether that artifact should run somewhere, and a three-field quality gate
plus a deploy window plus an approval flag is enough to encode that
decision for ordinary application code. The Pro-path judgment: an ordinary
app-layer release policy is not automatically safe for a model-artifact
release just because it runs through the same pipeline — deciding what
`eval_score_delta` and `is_canary_tested` should actually gate, and when a
safety-motivated regression (release 4) should override a normal
regression policy, is the real work this project asks you to reason
through.
