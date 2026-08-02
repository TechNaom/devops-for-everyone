# Exercise: `gitops_canary_controller.py` — A GitOps-Managed Canary Rollout, End to End

**Session 8.6 — Week 8 Lab: Mini Build Day**
**Format:** Fill in 3 TODO functions (stdlib only, no cluster/ArgoCD required) — ~45–60 minutes
**Files provided here:** `gitops_canary_controller.py`, `desired_state.json`, `observed_metrics.json`, `observed_metrics_low_sample.json`, `observed_metrics_regression.json`, `desired_state_at_25pct.json`, `observed_metrics_healthy_25pct.json`

---

## Why this exercise

Every prior session this week built one piece of the Continuous Delivery / GitOps story in
isolation: a release-readiness gate deciding ALLOW/BLOCK/NEEDS_APPROVAL for a single artifact
(8.1); deployment strategies and their real trade-offs (8.2); Git as the declared source of truth,
reconciled against observed cluster state (8.3); how ArgoCD/Flux actually perform that
reconciliation against a live cluster (8.4); and the promote/hold/rollback judgment call for a
model rollout specifically, gated on whether a sample is even large enough to trust (8.5). Today's
build is the synthesis — one small tool that reconciles a GitOps-declared canary rollout for **any**
two-version service, using every one of those ideas together: a declared desired state (8.3), a
gate-shaped decision (8.1), a canary rollout in flight (8.2), and 8.5's sample-size-before-trusting-
a-signal judgment applied generically instead of to a model specifically.

There's no `project/` folder for this session — this tool *is* the week's capstone, in the same
spirit as Session 7.6's `gpu-training-pool` module lab one week ago.

## What you're building

`gitops_canary_controller.py` reads two JSON files and decides what happens next:

- **`desired_state.json`** — the DECLARED state, as Git says it should be: `service`,
  `stable_version`, `canary_version`, `canary_traffic_pct` (the traffic percentage Git currently
  declares for the canary), `ramp_steps` (the promotion path, e.g. `[5, 25, 100]`), and `status`.
- **`observed_metrics.json`** — simulated OBSERVED reality for the canary's traffic slice:
  `observed.sample_size`, `observed.error_rate`, `observed.eval_score`, plus `baseline` (the
  stable version's own numbers, for reference) and `thresholds` (`min_sample_size`,
  `max_error_rate`, `min_eval_score` — what "good enough" means).

Your job is to fill in three functions:

1. **`evaluate_health_signal(observed_metrics)`** — decide whether the observed sample is even
   large enough to trust (`trusted`), and if so, whether it's healthy (`healthy`) — checking
   sample size FIRST and short-circuiting the quality checks if the sample's too small. This is
   Session 8.5's core judgment call: a canary with 47 requests that happens to look perfect is not
   evidence the canary is healthy, any more than 47 requests that happen to look bad is evidence
   of a regression.
2. **`decide_reconciliation_action(desired_state, trusted, healthy, reasons)`** — turn that health
   signal into one of `ADVANCE`, `HOLD`, `ROLLBACK`, or `PROMOTE`, using `desired_state`'s own
   `ramp_steps` as the promotion path (5% → 25% → 100%).
3. **`build_next_desired_state(desired_state, action, target_pct)`** — build the actual updated
   `desired_state.json`-shaped dict that decision implies. This is the part that's easy to skip and
   is the actual point of the exercise: in a real GitOps setup, the reconciliation decision *is*
   the next commit to the desired-state file, not a side log entry nobody reads.

Full docstrings for each TODO, including exact expected reason strings, are in the starter file
itself — read them closely before writing any code.

## The tasks

### Task 1 — Read both input files before writing any code

Open `desired_state.json` and `observed_metrics.json` side by side. Identify: what percent of
traffic is the canary declared to be at right now? What's the minimum sample size before its
metrics can be trusted? Is the sample in `observed_metrics.json` above or below that minimum? This
is the same "read before you fix" discipline Session 7.6 built for a Terraform module — know what
the file actually says before writing a check against it.

### Task 2 — Implement `evaluate_health_signal`

Follow the docstring's ordering exactly: check sample size first, and return immediately (with
`healthy=False`) if it's too small — don't fall through to checking `error_rate` or `eval_score`
at all. This mirrors Session 8.5's `ramp_decider.py` almost exactly; if you get stuck, that
session's exercise (`codebase/exercises/week-08/session-8.5/`) is the closest sibling to look at,
though its check is written as two separate functions where this one is a single combined check.

### Task 3 — Implement `decide_reconciliation_action`

The trickiest part is the `PROMOTE` branch: a canary that's healthy and trusted, but already at
its ramp's last step (or beyond), should `PROMOTE` — not try to "advance" past 100%. Test this
case specifically using `desired_state_at_25pct.json` + `observed_metrics_healthy_25pct.json`
once your implementation is done — that pair is healthy at the ramp's final step.

### Task 4 — Implement `build_next_desired_state`

This is the function that makes the whole tool a *GitOps* controller instead of just a report
generator: it has to actually update `stable_version` and `canary_version` on a `PROMOTE`, not
just bump `canary_traffic_pct` to 100. Read the docstring's four branches carefully — each action
touches a different, specific set of fields, and `ROLLBACK` deliberately does **not** delete
`canary_version` (a rolled-back canary is still a fact worth keeping visible, not erasing).

### Task 5 — Run all four scenarios and confirm your output matches the reference

```
python gitops_canary_controller.py desired_state.json observed_metrics.json
python gitops_canary_controller.py desired_state.json observed_metrics_low_sample.json
python gitops_canary_controller.py desired_state.json observed_metrics_regression.json
python gitops_canary_controller.py desired_state_at_25pct.json observed_metrics_healthy_25pct.json
```

You should see, in order: `ADVANCE` (5% → 25%), `HOLD` (sample too small), `ROLLBACK` (thresholds
breached), `PROMOTE` (25% → 100%, `stable_version` becomes `v2`). Compare your printed reports and
the `desired_state.next.json` each run writes against
[`codebase/solutions/week-08/session-8.6/README.md`](../../../solutions/week-08/session-8.6/README.md),
which has the exact verified output for all four.

## Debug the Reasoning

`observed_metrics_low_sample.json`'s numbers look *great* on their own — a 0% error rate and a
0.97 eval score, both comfortably better than baseline. And yet the correct decision for that file
is `HOLD`, not `ADVANCE`. Using this session's "done well vs. done technically" framing: what would
a "done technically" version of `evaluate_health_signal` do differently here, and why would it be
wrong even though it "passes" on every other test file? What's the actual risk of promoting a
canary on 47 requests, even ones that all looked fine?

## `genai-prompt-box` note

If you're working through this session's HTML exercise page, it includes a tailored prompt-box
exercise for asking an AI assistant to build a reconciliation controller like this one — worth
doing after you've filled in all three TODOs by hand, to compare your own reasoning against what
an assistant produces.

## What "done" looks like

- All three TODO functions are implemented — no `NotImplementedError` left anywhere.
- Running all four scenarios in Task 5 produces `ADVANCE`, `HOLD`, `ROLLBACK`, and `PROMOTE`
  respectively, matching the reference solution's documented output exactly.
- You can explain, in your own words, why `evaluate_health_signal` checks sample size before
  anything else, and what would go wrong if it didn't.
- You can explain why `build_next_desired_state`'s `PROMOTE` branch updates `stable_version` and
  `canary_version`, not just `canary_traffic_pct` — and why `ROLLBACK` deliberately leaves
  `canary_version` in place instead of clearing it.

## Checking your work

Compare your filled-in file against the worked reference in
[`codebase/solutions/week-08/session-8.6/`](../../../solutions/week-08/session-8.6/), which
includes the fully implemented `gitops_canary_controller.py` plus a README documenting real,
verified output for all four scenarios.

## Pro path

Extend `gitops_canary_controller.py` with one additional, genuinely useful check of your own
design — for instance, a `latency_p99_ms` threshold alongside `error_rate` and `eval_score`, or a
rule that refuses to `ADVANCE` more than once within some minimum observation window even if the
metrics look healthy (protecting against a canary that's healthy at low traffic but hasn't been
observed long enough at that level yet). Then write a short paragraph, from a platform-team lead's
seat, on which of this tool's checks you'd trust to run *fully automated* in a real GitOps pipeline
(auto-committing the next `desired_state.json` with no human in the loop) versus which should only
ever produce a recommendation a human reviews before merging — the same required-vs-advisory line
Sessions 1.6 through 7.6 have each raised, now applied to a live rollout decision.
