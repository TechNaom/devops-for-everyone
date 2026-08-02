# Exercise: Release-Readiness Gate Checker

**Session:** 8.1 — CD vs. CI
**Format:** Self-paced, stdlib-only Python — no real CI system or cloud account needed.

## The idea

This chapter's whole point is that a green CI result and a safe production
release are two different things — CI answers "is this change good?" and CD
answers "is this artifact running where it needs to be, safely?" This
exercise has you build the CD half of that boundary: a small gate checker
that takes what CI produced (`pipeline_result.json`) and a per-environment
release policy (`release_policy.json`) and decides, for one target
environment and one proposed deploy time, whether the release is
**ALLOW**, **BLOCK**, or **NEEDS_APPROVAL** — with a clear, specific reason.

## Files

- `pipeline_result.json` — what CI produced for one artifact: whether tests
  passed, coverage percentage, security-scan result, and the artifact's
  version.
- `release_policy.json` — one policy per environment (`dev`, `staging`,
  `prod`): minimum coverage required, whether manual approval is required,
  and an optional deploy-window restriction (blocked weekdays, blocked
  hours).
- `release_gate.py` — the script you'll complete. It loads both files,
  applies the gate logic, and prints a decision. Three `TODO` functions are
  left for you to fill in; loading, CLI parsing, and report printing are
  done for you.

## Your task

Open `release_gate.py` and complete the three `TODO` functions:

1. `check_quality_gates(pipeline_result, env_policy)` — return a list of
   reason strings for every quality gate the pipeline result fails against
   this environment's policy (tests not passed, coverage below minimum,
   or an unclean security scan where the environment blocks that).
2. `check_deploy_window(env_policy, deploy_time)` — return `None` if the
   proposed deploy time is allowed by this environment's deploy-window
   policy (or there's no restriction at all), or a reason string if it's
   blocked (wrong weekday, or outside allowed hours).
3. `decide(pipeline_result, env_policy, deploy_time)` — combine the two
   checks above into one `(decision, reasons)` result: `BLOCK` if any
   quality gate or the deploy window fails, `NEEDS_APPROVAL` if everything
   passes but the environment requires a human sign-off, `ALLOW`
   otherwise.

Once all three are implemented, running:

```
python release_gate.py pipeline_result.json release_policy.json prod 2026-08-07T21:30:00Z
```

should print a full decision with a clear reason.

## Sample output (from the reference solution)

Try all three environments against the given `pipeline_result.json`
(87% coverage, tests passed, clean security scan) at a Friday-evening
deploy time — notice how the same artifact gets three different verdicts
depending purely on *where* and *when* it's being released, which is
exactly the point: CI already gave its one verdict, and it doesn't change.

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
```

The `prod` policy blocks Friday deploys outright — the exact scenario the
lesson's "Friday Deploy Nobody Reviewed" story describes, except this time
the gate catches it before anything ships, not hours after an outage
starts. Try a Tuesday-morning deploy time against `prod` instead
(`2026-08-04T14:00:00Z`) and you should see `NEEDS_APPROVAL` — every
quality gate and the deploy window both pass, but `prod`'s policy still
requires a human to sign off before release.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-08/session-8.1/`](../../solutions/week-08/session-8.1/)
— run the reference `release_gate.py` against the same files and the same
deploy times and confirm your output matches.

## Verifying it actually runs

```
python -m py_compile release_gate.py
python release_gate.py pipeline_result.json release_policy.json dev 2026-08-07T21:30:00Z
python release_gate.py pipeline_result.json release_policy.json staging 2026-08-07T21:30:00Z
python release_gate.py pipeline_result.json release_policy.json prod 2026-08-07T21:30:00Z
python release_gate.py pipeline_result.json release_policy.json prod 2026-08-04T14:00:00Z
```

The first command should produce no output (syntactically valid). The rest
should each print a full decision, once your three `TODO`s are
implemented — no stack traces.
