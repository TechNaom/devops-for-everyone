# Solution: HPA Decision-Loop Simulator

Reference implementation for [`codebase/exercises/week-06/session-6.3/`](../../../exercises/week-06/session-6.3/).

## Run it

```
python hpa_sim.py metric_trace.json
```

## What the four completed functions do

- `raw_desired_replicas(current_replicas, metric_value, target_metric_value)`
  — `math.ceil(current_replicas * (metric_value / target_metric_value))`,
  HPA's core formula, unclamped.
- `within_tolerance(current_replicas, raw_desired, tolerance)` —
  `abs(raw_desired - current_replicas) / current_replicas <= tolerance`.
- `clamp_replicas(desired, min_replicas, max_replicas)` —
  `max(min_replicas, min(desired, max_replicas))`.
- `run_hpa_loop(samples, config)` — loops over ticks, computing the raw
  desired count and clamping it, then branching: within tolerance is
  `NO_CHANGE`; clamped above current is an immediate `SCALE_UP`; clamped
  below current is either `SCALE_DOWN` (if at least
  `scale_down_stabilization_ticks` ticks have passed since the last
  scale-down, or none has happened yet) or `HELD_STABILIZATION` otherwise.

## Verified output against the sample data

Actually run against `metric_trace.json` (target=50, min=2, max=10,
tolerance=0.1, stabilization=3 ticks, starting at 3 replicas):

```
HPA decision-loop report
========================================================================
  target=50  min=2  max=10  tolerance=0.1  scale_down_stabilization_ticks=3
------------------------------------------------------------------------
  tick  metric  before   raw  after  action
------------------------------------------------------------------------
     0      45       3     3      3  NO_CHANGE
     1      48       3     3      3  NO_CHANGE
     2      52       3     4      4  SCALE_UP
     3      90       4     8      8  SCALE_UP
     4      95       8    16     10  SCALE_UP
     5      88      10    18     10  NO_CHANGE
     6      60      10    12     10  NO_CHANGE
     7      50      10    10     10  NO_CHANGE
     8      22      10     5      5  SCALE_DOWN
     9      15       5     2      5  HELD_STABILIZATION
    10      10       5     1      5  HELD_STABILIZATION
    11      10       5     1      2  SCALE_DOWN
    12      10       2     1      2  NO_CHANGE
    13      55       2     3      3  SCALE_UP
    14      58       3     4      4  SCALE_UP
------------------------------------------------------------------------
  Ticks: 15  |  Scale-ups: 5  |  Scale-downs: 2  |  Held by stabilization: 2
```

## Reading the interesting ticks

- **Tick 4** shows the `max_replicas` ceiling doing its job: the raw
  desired count is 16, clamped down to 10, and HPA scales up to exactly
  the ceiling rather than going further.
- **Tick 8** is a first scale-down — nothing blocks it because
  `last_scale_down_tick` hasn't been set yet.
- **Ticks 9 and 10** are scale-down candidates too (raw desired keeps
  dropping), but both are **held**: tick 9 is only 1 tick after the tick-8
  scale-down (`1 < 3`), and tick 10 is only 2 ticks after (`2 < 3`).
- **Tick 11** is exactly 3 ticks after tick 8 (`11 - 8 = 3 >= 3`), so the
  stabilization window has elapsed and the scale-down is finally allowed,
  landing on the `min_replicas` floor of 2.
- **Ticks 13–14** confirm scale-up is never subject to the stabilization
  window at all — it fires on the very next tick where the signal exceeds
  tolerance, regardless of how recently a scale-down happened.

## Verified

```
python -m py_compile hpa_sim.py   # no output = syntactically valid
python hpa_sim.py metric_trace.json   # prints full report, no traceback
```

Actually run and confirmed against this exact `metric_trace.json` — the
output above is the real output of this script, not a hypothetical.
