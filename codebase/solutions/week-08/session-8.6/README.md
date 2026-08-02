# Reference Solution: `gitops_canary_controller.py`

**Session 8.6 — Week 8 Lab: Mini Build Day**

Fully implemented, run and verified. This is the worked reference for the exercise in
[`codebase/exercises/week-08/session-8.6/`](../../../exercises/week-08/session-8.6/).

## What this is

One small, end-to-end simulation of Week 8's whole concept chain, in one runnable tool:

- **`desired_state.json`** — the DECLARED state, exactly as a GitOps agent (8.3, 8.4) would read
  it out of Git: which version is `stable`, which version is the `canary`, and what percent of
  traffic the canary is declared to be receiving right now.
- **`observed_metrics.json`** — simulated OBSERVED reality for the canary's traffic slice: how
  many requests it actually saw, its error rate, and an eval-score-equivalent quality signal,
  plus the stable version's own baseline numbers and the thresholds that define "good enough."
- **`gitops_canary_controller.py`** — reconciles the two, using 8.5's sample-size-before-trusting-
  a-signal judgment and 8.1's gate-shaped decision logic, and decides one of four actions:
  `ADVANCE`, `HOLD`, `ROLLBACK`, or `PROMOTE` — then writes an **updated `desired_state.json`-shaped
  file** reflecting that decision, because in a real GitOps setup the reconciliation decision *is*
  the next commit to the desired-state file, not a side log entry.

No cluster, no ArgoCD, no real traffic-splitting proxy — everything here is stdlib-only Python
reasoning over two JSON files, the same constraint every other exercise in this repo runs under.

## Running it

```
python gitops_canary_controller.py desired_state.json observed_metrics.json
```

This writes the updated state to `desired_state.next.json` by default (never overwrites the
input file — pass `--out <path>` to choose a different destination).

## Verified output — four scenarios

All four were actually run against this solution; output below is real, not hand-written.

### 1. `ADVANCE` — canary at 5%, healthy metrics, adequate sample

```
python gitops_canary_controller.py desired_state.json observed_metrics.json
```

```
GitOps Canary Reconciliation
============================
Service:          checkout-api
Stable version:   v1
Canary version:   v2
Declared (Git):   canary at 5% traffic, status=canarying
Observed (live):  sample_size=640 (min required 500), error_rate=1.1% (ceiling 2.0%), eval_score=0.92 (floor 0.88)

Decision: ADVANCE -> canary_traffic_pct = 25
Reasons:
  - sample size 640 is adequate; error rate 1.1% and eval score 0.92 are both within threshold

Updated desired_state (the next Git commit this reconciliation implies):
{
  "service": "checkout-api",
  "stable_version": "v1",
  "canary_version": "v2",
  "canary_traffic_pct": 25,
  "ramp_steps": [
    5,
    25,
    100
  ],
  "status": "canarying"
}

Wrote updated desired state to desired_state.next.json
```

### 2. `HOLD` — sample too small to trust either way

```
python gitops_canary_controller.py desired_state.json observed_metrics_low_sample.json
```

```
Decision: HOLD -> canary_traffic_pct = 5
Reasons:
  - sample size 47 is below the minimum 500 needed to trust this slice's metrics yet -- neither a promote nor a rollback should be based on this few observations
```

Note the metrics in `observed_metrics_low_sample.json` actually look *great* (0% error rate,
0.97 eval score) — and the controller still refuses to act on them. That's the point: 47 requests
can't prove a canary is healthy any more reliably than it could prove one is broken.

### 3. `ROLLBACK` — adequate sample, thresholds breached

```
python gitops_canary_controller.py desired_state.json observed_metrics_regression.json
```

```
Decision: ROLLBACK -> canary_traffic_pct = 0
Reasons:
  - error rate 4.1% exceeds the allowed ceiling of 2.0% (baseline is 0.8%)
  - eval score 0.79 is below the floor of 0.88 (baseline is 0.94)

Updated desired_state (the next Git commit this reconciliation implies):
{
  "service": "checkout-api",
  "stable_version": "v1",
  "canary_version": "v2",
  "canary_traffic_pct": 0,
  "ramp_steps": [5, 25, 100],
  "status": "rolled_back"
}
```

### 4. `PROMOTE` — healthy at the ramp's final step

```
python gitops_canary_controller.py desired_state_at_25pct.json observed_metrics_healthy_25pct.json
```

```
Decision: PROMOTE -> canary_traffic_pct = 100
Reasons:
  - sample size 3100 is adequate; error rate 0.9% and eval score 0.94 are both within threshold

Updated desired_state (the next Git commit this reconciliation implies):
{
  "service": "checkout-api",
  "stable_version": "v2",
  "canary_version": null,
  "canary_traffic_pct": 100,
  "ramp_steps": [5, 25, 100],
  "status": "stable"
}
```

Notice `stable_version` becomes `"v2"` and `canary_version` becomes `null` — a full promotion
retires the old stable version and the canary designation both, exactly the state a real GitOps
repo would declare once a rollout finishes.

## Design notes (why it's built this way)

- **Sample size is checked before anything else, and short-circuits everything below it** —
  Session 8.5's core judgment call, applied here to a generic service instead of a model. A canary
  with 47 requests that "looks" perfect gets `HOLD`, not `ADVANCE` — a small sample can't prove
  health any more than it can prove a regression.
- **The desired-state file is the actual source of truth, not an output log.** The script doesn't
  just print a verdict — it writes a new `desired_state.json`-shaped file, because that's what a
  real reconciliation loop (8.3, 8.4) actually produces: the next commit to the file Git treats as
  authoritative. A version of this tool that only printed "ADVANCE to 25%" to stdout would have
  built a report generator, not a GitOps controller.
- **Mismatched inputs are rejected outright**, not silently reconciled — if `desired_state.json`
  and `observed_metrics.json` disagree about which service or which canary version they're
  describing, the script refuses to guess and exits with an error. Reconciling metrics against the
  wrong declared state is worse than reconciling nothing at all.

## Checking your work

If you're comparing this against your own filled-in `codebase/exercises/week-08/session-8.6/`
attempt: run all four scenarios above against your implementation and confirm your output matches
this file's, action-for-action and `canary_traffic_pct`-for-`canary_traffic_pct`.
