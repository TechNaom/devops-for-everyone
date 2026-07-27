#!/usr/bin/env python3
"""
HPA Decision-Loop Simulator -- Session 6.3, Autoscaling.

Replays a time series of metric samples (e.g. average CPU utilization
across a Deployment's replicas, one sample per "tick") through the actual
Horizontal Pod Autoscaler scaling formula:

    desiredReplicas = ceil(currentReplicas * (currentMetricValue / targetMetricValue))

...but also enforces the two dampening mechanisms real HPA uses so it
doesn't thrash on every single sample:

  - A TOLERANCE BAND: if the raw desired replica count is within
    `tolerance` (a fraction, e.g. 0.1 = 10%) of the current replica count,
    HPA takes no action at all -- this is noise, not a real signal.

  - An asymmetric SCALE-DOWN STABILIZATION WINDOW: HPA scales UP
    immediately whenever the formula says to, but only scales DOWN if at
    least `scale_down_stabilization_ticks` have passed since the last
    scale-down action. This is what keeps HPA from eagerly shrinking the
    moment load dips, only to have to scale right back up a tick later.

No real cluster, no third-party packages -- stdlib only.

Run it:

    python hpa_sim.py metric_trace.json
"""

import argparse
import json
import math
import sys


# ---------------------------------------------------------------------------
# TODO 1: raw_desired_replicas
#
# Implement HPA's core formula exactly:
#
#     desired = ceil(current_replicas * (metric_value / target_metric_value))
#
# Return an int. Do NOT clamp to min/max or apply tolerance here -- that
# happens in later steps. This function is purely the raw arithmetic.
# ---------------------------------------------------------------------------
def raw_desired_replicas(current_replicas, metric_value, target_metric_value):
    raise NotImplementedError("TODO 1: implement raw_desired_replicas")


# ---------------------------------------------------------------------------
# TODO 2: within_tolerance
#
# Return True if `raw_desired` is close enough to `current_replicas` that
# real HPA would treat it as noise and take NO scaling action at all.
# Specifically: return True if
#
#     abs(raw_desired - current_replicas) / current_replicas <= tolerance
#
# (current_replicas is always >= 1, so no need to guard division by zero.)
# ---------------------------------------------------------------------------
def within_tolerance(current_replicas, raw_desired, tolerance):
    raise NotImplementedError("TODO 2: implement within_tolerance")


# ---------------------------------------------------------------------------
# TODO 3: clamp_replicas
#
# Return `desired`, clamped so it never goes below `min_replicas` or above
# `max_replicas`.
# ---------------------------------------------------------------------------
def clamp_replicas(desired, min_replicas, max_replicas):
    raise NotImplementedError("TODO 3: implement clamp_replicas")


# ---------------------------------------------------------------------------
# TODO 4: run_hpa_loop
#
# Given `samples` (a list of {"tick": int, "metric_value": number} dicts, in
# tick order) and `config` (a dict with initial_replicas, target_metric_value,
# min_replicas, max_replicas, tolerance, scale_down_stabilization_ticks),
# simulate the HPA control loop across every tick and return a list of
# per-tick result dicts, each with these keys:
#
#   tick, metric_value, replicas_before, raw_desired, replicas_after, action
#
# `action` must be one of these four strings:
#
#   "SCALE_UP"             -- raw desired (clamped) is greater than current
#                             replicas, and it's NOT within tolerance.
#                             HPA scales up immediately -- apply it now.
#   "SCALE_DOWN"           -- raw desired (clamped) is less than current
#                             replicas, it's NOT within tolerance, AND at
#                             least `scale_down_stabilization_ticks` ticks
#                             have passed since the last SCALE_DOWN action
#                             (or since the start, if there hasn't been one
#                             yet). Apply it now, and remember this tick as
#                             the most recent scale-down.
#   "HELD_STABILIZATION"   -- raw desired (clamped) is less than current
#                             replicas and NOT within tolerance, but the
#                             stabilization window blocks it (not enough
#                             ticks have passed since the last scale-down).
#                             replicas_after == replicas_before -- no change.
#   "NO_CHANGE"            -- within_tolerance is True. replicas_after ==
#                             replicas_before -- no change.
#
# Work through the logic in this order for each tick:
#   1. Compute raw_desired = raw_desired_replicas(current, metric_value, target).
#   2. Clamp it: clamped = clamp_replicas(raw_desired, min_replicas, max_replicas).
#   3. If within_tolerance(current, clamped, tolerance): action = NO_CHANGE,
#      replicas_after = current.
#   4. Else if clamped > current: action = SCALE_UP, replicas_after = clamped,
#      update current_replicas for the next tick.
#   5. Else (clamped < current): check the stabilization window. If enough
#      ticks have passed since the last scale-down (or none has happened
#      yet), action = SCALE_DOWN, replicas_after = clamped, update
#      current_replicas AND remember this tick as the last scale-down tick.
#      Otherwise action = HELD_STABILIZATION, replicas_after = current
#      (no change).
# ---------------------------------------------------------------------------
def run_hpa_loop(samples, config):
    raise NotImplementedError("TODO 4: implement run_hpa_loop")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def load_trace(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["config"], data["samples"]


def print_report(config, results):
    print("HPA decision-loop report")
    print("=" * 72)
    print(f"  target={config['target_metric_value']}  "
          f"min={config['min_replicas']}  max={config['max_replicas']}  "
          f"tolerance={config['tolerance']}  "
          f"scale_down_stabilization_ticks={config['scale_down_stabilization_ticks']}")
    print("-" * 72)
    print(f"  {'tick':>4}  {'metric':>6}  {'before':>6}  {'raw':>4}  "
          f"{'after':>5}  action")
    print("-" * 72)
    for r in results:
        print(f"  {r['tick']:>4}  {r['metric_value']:>6}  "
              f"{r['replicas_before']:>6}  {r['raw_desired']:>4}  "
              f"{r['replicas_after']:>5}  {r['action']}")
    scale_ups = sum(1 for r in results if r["action"] == "SCALE_UP")
    scale_downs = sum(1 for r in results if r["action"] == "SCALE_DOWN")
    held = sum(1 for r in results if r["action"] == "HELD_STABILIZATION")
    print("-" * 72)
    print(f"  Ticks: {len(results)}  |  Scale-ups: {scale_ups}  |  "
          f"Scale-downs: {scale_downs}  |  Held by stabilization: {held}")


def main():
    parser = argparse.ArgumentParser(description="HPA decision-loop simulator")
    parser.add_argument("trace_file", help="Path to a metric_trace.json file")
    args = parser.parse_args()

    config, samples = load_trace(args.trace_file)
    results = run_hpa_loop(samples, config)
    print_report(config, results)


if __name__ == "__main__":
    sys.exit(main())
