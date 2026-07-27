#!/usr/bin/env python3
"""
HPA Decision-Loop Simulator -- Session 6.3, Autoscaling.
Reference solution.

See the exercise scaffold at
codebase/exercises/week-06/session-6.3/hpa_sim.py for the full docstring
explaining what this simulates and why.

Run it:

    python hpa_sim.py metric_trace.json
"""

import argparse
import json
import math
import sys


def raw_desired_replicas(current_replicas, metric_value, target_metric_value):
    """HPA's core formula: ceil(current * (metric / target)), unclamped."""
    return math.ceil(current_replicas * (metric_value / target_metric_value))


def within_tolerance(current_replicas, raw_desired, tolerance):
    """True if raw_desired is close enough to current_replicas to be noise."""
    return abs(raw_desired - current_replicas) / current_replicas <= tolerance


def clamp_replicas(desired, min_replicas, max_replicas):
    """Clamp desired replica count to [min_replicas, max_replicas]."""
    return max(min_replicas, min(desired, max_replicas))


def run_hpa_loop(samples, config):
    """
    Simulate the HPA control loop across every tick in `samples`.

    Scale-up happens immediately whenever the (clamped) desired replica
    count exceeds the current one and it's outside the tolerance band.
    Scale-down only happens if it's also been at least
    `scale_down_stabilization_ticks` ticks since the last scale-down --
    otherwise the decision is HELD_STABILIZATION, matching real HPA's
    asymmetric "scale up fast, scale down cautiously" behavior.
    """
    target = config["target_metric_value"]
    min_replicas = config["min_replicas"]
    max_replicas = config["max_replicas"]
    tolerance = config["tolerance"]
    stabilization_ticks = config["scale_down_stabilization_ticks"]

    current_replicas = config["initial_replicas"]
    last_scale_down_tick = None
    results = []

    for sample in samples:
        tick = sample["tick"]
        metric_value = sample["metric_value"]
        replicas_before = current_replicas

        raw = raw_desired_replicas(current_replicas, metric_value, target)
        clamped = clamp_replicas(raw, min_replicas, max_replicas)

        if within_tolerance(current_replicas, clamped, tolerance):
            action = "NO_CHANGE"
            replicas_after = current_replicas
        elif clamped > current_replicas:
            action = "SCALE_UP"
            replicas_after = clamped
            current_replicas = clamped
        else:
            # clamped < current_replicas: a scale-down candidate.
            ticks_since_last = (
                tick - last_scale_down_tick
                if last_scale_down_tick is not None
                else stabilization_ticks
            )
            if ticks_since_last >= stabilization_ticks:
                action = "SCALE_DOWN"
                replicas_after = clamped
                current_replicas = clamped
                last_scale_down_tick = tick
            else:
                action = "HELD_STABILIZATION"
                replicas_after = current_replicas

        results.append({
            "tick": tick,
            "metric_value": metric_value,
            "replicas_before": replicas_before,
            "raw_desired": raw,
            "replicas_after": replicas_after,
            "action": action,
        })

    return results


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise scaffold.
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
