# Exercise: HPA Decision-Loop Simulator

**Session:** 6.3 — Autoscaling
**Format:** Self-paced, stdlib-only Python — no real cluster needed.

## The idea

The Horizontal Pod Autoscaler's core decision is one formula —
`ceil(currentReplicas * (currentMetricValue / targetMetricValue))` — but
real HPA doesn't apply that formula blindly on every single metric sample.
It dampens the result with a **tolerance band** (small deviations from
target are treated as noise, not a signal to act on) and an **asymmetric
stabilization window** that lets it scale up immediately but makes it wait
before scaling back down, so it doesn't shrink capacity the moment load
dips only to need it back a tick later.

This exercise has you replay a synthetic time series of metric samples
(think: average CPU utilization sampled every tick) through that exact
logic, so you can see precisely when HPA would scale up, scale down, hold
off because of the stabilization window, or do nothing because the signal
is within tolerance.

## Files

- `metric_trace.json` — HPA config (target metric value, min/max replicas,
  tolerance, stabilization window) plus 15 ticks of a synthetic metric
  trace: a rise, a spike, a cooldown, a dip, and a second smaller rise.
- `hpa_sim.py` — the script you'll complete. It loads the JSON, runs the
  simulated HPA control loop tick by tick, and prints a per-tick decision
  report. Four `TODO` functions are left for you to fill in; data loading,
  the report printer, and the CLI entry point are done for you.

## Your task

Open `hpa_sim.py` and complete the four `TODO` functions:

1. `raw_desired_replicas(current_replicas, metric_value, target_metric_value)`
   — HPA's core formula, unclamped: `ceil(current * (metric / target))`.
2. `within_tolerance(current_replicas, raw_desired, tolerance)` — `True` if
   the raw desired count is close enough to the current count (within the
   given fraction) that HPA would treat it as noise and do nothing.
3. `clamp_replicas(desired, min_replicas, max_replicas)` — clamp a desired
   replica count into `[min_replicas, max_replicas]`.
4. `run_hpa_loop(samples, config)` — the full per-tick control loop: compute
   the raw desired count, clamp it, then decide `NO_CHANGE`, `SCALE_UP`,
   `SCALE_DOWN`, or `HELD_STABILIZATION` following the exact rules spelled
   out in the docstring above the function (scale up immediately if outside
   tolerance; scale down only if also outside the stabilization window
   since the last scale-down).

Once all four are implemented correctly, running:

```
python hpa_sim.py metric_trace.json
```

should print one decision line per tick (15 total), plus a summary count of
scale-ups, scale-downs, and stabilization holds.

## What to look for in your own output

`metric_trace.json` is built to exercise every branch of the decision
logic, not just the obvious "load goes up, load goes down" case:

- **Ticks 0–1** sit close enough to the 50 target that nothing happens —
  the tolerance band absorbing normal noise.
- **Ticks 2–4** are a real spike; HPA scales up on each of these ticks in a
  row, hitting the configured `max_replicas` ceiling by tick 4.
- **Ticks 8–11** are the interesting part: the metric drops sharply at
  tick 8, and HPA scales down immediately (nothing blocks a *first*
  scale-down) — but the *next* scale-down candidate, one tick later, gets
  **held** by the stabilization window, and stays held for a second tick,
  before finally being allowed through once enough ticks have passed.
  Confirm you can explain, from your own output, exactly which ticks get
  held and why, using the `scale_down_stabilization_ticks` value in the
  config.
- **Ticks 13–14** show a second, smaller scale-up — proving scale-up never
  gets blocked by the stabilization window, only scale-down does.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-06/session-6.3/`](../../solutions/week-06/session-6.3/)
— run the reference `hpa_sim.py` against the same `metric_trace.json` and
confirm your output matches line for line.

## Verifying it actually runs

```
python -m py_compile hpa_sim.py
python hpa_sim.py metric_trace.json
```

If the first command produces no output, the file is syntactically valid.
The second should print one line per tick plus a summary — no stack traces.

## A note on realism

This simulator captures the actual HPA scaling formula and its two real
dampening mechanisms (tolerance band, asymmetric stabilization window)
correctly. It deliberately leaves out everything else real HPA has to deal
with in production: multiple simultaneous metrics, the metrics-server/
custom-metrics-API plumbing that produces the `metric_value` in the first
place, and the fact that a "tick" here is instantaneous while real HPA
polls on an interval (15 seconds by default) against metrics that are
themselves already an average over a sampling window. This is for building
correct intuition about the decision logic, not a claim that it's a
complete HPA implementation — and, as with every exercise in this program,
there's no live Kubernetes cluster involved; this is a pure logic
simulation you can run and validate entirely offline.
