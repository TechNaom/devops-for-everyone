# Solution: Release-Readiness Gate Checker

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `check_quality_gates(pipeline_result, env_policy)` | A list of reason strings for every failed gate | Three independent checks: `tests_passed` must be `True`; `coverage_pct` must be `>= min_coverage`; if the environment blocks unclean scans, `security_scan` must equal `"clean"`. Any, all, or none can fail — each failure appends its own reason. |
| `check_deploy_window(env_policy, deploy_time)` | `None` (allowed) or a reason string (blocked) | If `deploy_window` is falsy, no restriction. Otherwise checks the deploy time's weekday name against `blocked_weekdays`, then its UTC hour against `blocked_before_hour_utc` / `blocked_after_hour_utc`. |
| `decide(pipeline_result, env_policy, deploy_time)` | `(decision, reasons)` | Quality gates are checked first — any failure is an automatic `BLOCK`, regardless of anything else. Then the deploy window — a window violation is also `BLOCK`. Only if both pass does `requires_manual_approval` get consulted, producing `NEEDS_APPROVAL` or `ALLOW`. |

## Sample input / output

Given this repo's `pipeline_result.json` (tests passed, 87% coverage, clean
security scan) and `release_policy.json` (three environments: `dev`,
`staging`, `prod`), the same artifact gets three different verdicts
depending purely on *where* and *when* it's released — CI already gave its
one verdict, and it doesn't change:

```
$ python release_gate.py pipeline_result.json release_policy.json dev 2026-08-07T21:30:00Z
Decision: ALLOW
Reasons: all quality gates and deploy-window checks passed.

$ python release_gate.py pipeline_result.json release_policy.json staging 2026-08-07T21:30:00Z
Decision: ALLOW
Reasons: all quality gates and deploy-window checks passed.

$ python release_gate.py pipeline_result.json release_policy.json prod 2026-08-07T21:30:00Z
Decision: BLOCK
Reasons:
  - deploys are blocked on Friday

$ python release_gate.py pipeline_result.json release_policy.json prod 2026-08-04T14:00:00Z
Decision: NEEDS_APPROVAL
Reasons:
  - this environment requires a human approval before release
```

## Why each decision comes out the way it does

- **`dev` and `staging`, Friday evening — both `ALLOW`.** Neither
  environment's policy sets a `deploy_window` at all, and the artifact
  clears both environments' coverage bars (`0%` and `70%` respectively)
  with a clean scan. Neither requires manual approval either, so there's
  nothing left to block or gate on — the release proceeds automatically,
  which is exactly right for lower-stakes environments a Continuous
  Deployment-style flow can reasonably auto-promote into.
- **`prod`, Friday evening — `BLOCK`.** Every quality gate passes (the
  artifact itself is fine), but `prod`'s deploy window blocks Friday
  entirely — this is the lesson's "Friday Deploy Nobody Reviewed" story,
  except this time the block happens *before* anything ships, not hours
  into an outage nobody's watching for over the weekend.
- **`prod`, Tuesday midday — `NEEDS_APPROVAL`.** Same artifact, same
  quality gates, this time a weekday during business hours — the deploy
  window has nothing to object to. But `prod`'s policy still sets
  `requires_manual_approval: true`, so the gate doesn't auto-release even
  though nothing is technically wrong with the artifact — a human still
  has to make the explicit release call, exactly the Continuous Delivery
  (not Deployment) posture the lesson argues is the right default for
  anything expensive or hard to reverse.

Notice `check_quality_gates` is checked *before* the deploy window in
`decide` — a broken artifact should never get to "well, at least it's the
right time to ship it." Order encodes priority here, not just convenience.

## Verifying this script and its data

```
python -m py_compile release_gate.py
python release_gate.py pipeline_result.json release_policy.json dev 2026-08-07T21:30:00Z
python release_gate.py pipeline_result.json release_policy.json staging 2026-08-07T21:30:00Z
python release_gate.py pipeline_result.json release_policy.json prod 2026-08-07T21:30:00Z
python release_gate.py pipeline_result.json release_policy.json prod 2026-08-04T14:00:00Z
```

All five commands were run against this solution to produce the output
above verbatim.
