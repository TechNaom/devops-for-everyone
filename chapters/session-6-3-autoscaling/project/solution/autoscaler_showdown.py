#!/usr/bin/env python3
"""
Autoscaler Showdown: CPU/Utilization-Style HPA vs. Queue-Depth-Based
Custom Scaler for Inference -- Session 6.3, Autoscaling. Reference solution.

See the project starter at
chapters/session-6-3-autoscaling/project/autoscaler_showdown.py for the
full docstring explaining what this simulates and why.

Run it:

    python autoscaler_showdown.py traffic_trace_project.json
"""

import argparse
import json
import math
import sys


def hpa_style_desired_total(current_committed, utilization, target_utilization,
                             min_replicas, max_replicas):
    """HPA-style: scale relative to current committed replicas, based on
    how saturated existing capacity is."""
    raw = math.ceil(current_committed * (utilization / target_utilization))
    return max(min_replicas, min(raw, max_replicas))


def queue_depth_desired_total(backlog_after, target_queue_depth_per_replica,
                               min_replicas, max_replicas):
    """Queue-depth-style: scale directly off how large the backlog is,
    independent of how many replicas are currently committed."""
    raw = math.ceil(backlog_after / target_queue_depth_per_replica)
    return max(min_replicas, min(raw, max_replicas))


def simulate(trace, strategy):
    """
    Simulate one strategy ("hpa" or "queue_depth") tick by tick against
    trace["incoming_requests"], enforcing the same boot-lag cold-start
    delay for both strategies -- see the module docstring for the full
    per-tick algorithm.
    """
    capacity_per_replica = trace["capacity_per_replica"]
    boot_lag_ticks = trace["boot_lag_ticks"]
    min_replicas = trace["min_replicas"]
    max_replicas = trace["max_replicas"]
    target_utilization = trace["target_utilization"]
    target_queue_depth_per_replica = trace["target_queue_depth_per_replica"]

    replicas_ready = min_replicas
    pending = []  # list of [ready_tick, count]
    backlog = 0
    results = []

    for tick, incoming in enumerate(trace["incoming_requests"]):
        # 1. Land any pending replicas that have finished booting.
        still_pending = []
        for ready_tick, count in pending:
            if ready_tick <= tick:
                replicas_ready += count
            else:
                still_pending.append([ready_tick, count])
        pending = still_pending

        # 2-7. Demand, capacity, service, backlog, utilization.
        backlog_before = backlog
        demand = backlog_before + incoming
        capacity = replicas_ready * capacity_per_replica
        served = min(demand, capacity)
        backlog_after = demand - served
        utilization = (served / capacity) if capacity > 0 else 1.0

        # 8. Committed replicas = ready + still-booting.
        replicas_committed = replicas_ready + sum(c for _, c in pending)

        # 9. Strategy-specific desired total.
        if strategy == "hpa":
            desired_total = hpa_style_desired_total(
                replicas_committed, utilization, target_utilization,
                min_replicas, max_replicas,
            )
        elif strategy == "queue_depth":
            desired_total = queue_depth_desired_total(
                backlog_after, target_queue_depth_per_replica,
                min_replicas, max_replicas,
            )
        else:
            raise ValueError(f"Unknown strategy: {strategy!r}")

        # 10-12. Apply the scaling decision.
        if desired_total > replicas_committed:
            pending.append([tick + boot_lag_ticks, desired_total - replicas_committed])
            replicas_committed = desired_total
            action = "SCALE_UP"
        elif desired_total < replicas_ready:
            replicas_ready = max(desired_total, min_replicas)
            replicas_committed = replicas_ready + sum(c for _, c in pending)
            action = "SCALE_DOWN"
        else:
            action = "NO_CHANGE"

        # 13. Carry the backlog forward.
        backlog = backlog_after

        # 14. Record this tick.
        results.append({
            "tick": tick,
            "incoming": incoming,
            "backlog_before": backlog_before,
            "capacity": capacity,
            "served": served,
            "backlog_after": backlog_after,
            "utilization": utilization,
            "replicas_ready": replicas_ready,
            "replicas_committed": replicas_committed,
            "action": action,
        })

    return results


def compare_strategies(trace):
    """Run both strategies against the same trace and summarize each."""
    comparison = {}
    for strategy in ("hpa", "queue_depth"):
        results = simulate(trace, strategy)
        comparison[strategy] = {
            "results": results,
            "total_backlog_ticks": sum(r["backlog_after"] for r in results),
            "peak_backlog": max(r["backlog_after"] for r in results),
            "total_replica_ticks": sum(r["replicas_ready"] for r in results),
        }
    return comparison


# ---------------------------------------------------------------------------
# Everything below this line is identical to the project starter.
# ---------------------------------------------------------------------------

def load_trace(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def print_strategy_report(name, summary):
    print(f"\nStrategy: {name}")
    print("-" * 88)
    print(f"  {'tick':>4}  {'incoming':>8}  {'backlog_before':>14}  "
          f"{'capacity':>8}  {'served':>6}  {'backlog_after':>13}  "
          f"{'util':>5}  {'ready':>5}  {'committed':>9}  action")
    print("-" * 88)
    for r in summary["results"]:
        print(f"  {r['tick']:>4}  {r['incoming']:>8}  {r['backlog_before']:>14}  "
              f"{r['capacity']:>8}  {r['served']:>6}  {r['backlog_after']:>13}  "
              f"{r['utilization']:>5.2f}  {r['replicas_ready']:>5}  "
              f"{r['replicas_committed']:>9}  {r['action']}")
    print("-" * 88)
    print(f"  total_backlog_ticks={summary['total_backlog_ticks']}   "
          f"peak_backlog={summary['peak_backlog']}   "
          f"total_replica_ticks={summary['total_replica_ticks']}")


def print_comparison(comparison):
    print("Autoscaler Showdown: hpa-style vs. queue-depth-style")
    print("=" * 88)
    for name in ("hpa", "queue_depth"):
        print_strategy_report(name, comparison[name])

    print("\n" + "=" * 88)
    print("Head-to-head summary")
    print("=" * 88)
    hpa = comparison["hpa"]
    qd = comparison["queue_depth"]
    print(f"  {'metric':<24}{'hpa':>15}{'queue_depth':>15}")
    print(f"  {'total_backlog_ticks':<24}{hpa['total_backlog_ticks']:>15}"
          f"{qd['total_backlog_ticks']:>15}")
    print(f"  {'peak_backlog':<24}{hpa['peak_backlog']:>15}"
          f"{qd['peak_backlog']:>15}")
    print(f"  {'total_replica_ticks':<24}{hpa['total_replica_ticks']:>15}"
          f"{qd['total_replica_ticks']:>15}")


def main():
    parser = argparse.ArgumentParser(description="Autoscaler showdown simulator")
    parser.add_argument("trace_file", help="Path to a traffic_trace_project.json file")
    args = parser.parse_args()

    trace = load_trace(args.trace_file)
    comparison = compare_strategies(trace)
    print_comparison(comparison)


if __name__ == "__main__":
    sys.exit(main())
