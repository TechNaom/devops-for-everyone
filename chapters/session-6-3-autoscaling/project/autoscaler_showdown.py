#!/usr/bin/env python3
"""
Autoscaler Showdown: CPU/Utilization-Style HPA vs. Queue-Depth-Based
Custom Scaler for Inference -- Session 6.3, Autoscaling. Pro-path project.

Simulates a synthetic inference-traffic spike hitting a GPU-backed
model-serving Deployment TWICE, under two different scaling strategies,
both constrained by the same realistic GPU node boot-and-model-load delay
(`boot_lag_ticks`) -- a newly "scaled up" replica does not serve a single
request until that many ticks have passed, exactly Part 4's cold-start
point from the lesson:

  - "hpa"         -- a CPU/utilization-style strategy: scale relative to
                     current committed replica count, based on how
                     saturated existing capacity is (utilization =
                     served / capacity). This is what HPA does by default
                     when pointed at CPU, applied here to a utilization
                     proxy instead.
  - "queue_depth" -- a custom-metrics-style strategy: scale directly off
                     how large the backlog of unserved requests actually
                     is, targeting a fixed backlog-per-replica number --
                     the queue-depth/requests-in-flight metric the lesson
                     argues is a better fit for inference workloads.

Both strategies run against the IDENTICAL traffic trace and the IDENTICAL
boot-lag constraint -- neither gets to cheat by scaling instantly. The
only difference is WHAT SIGNAL each one reacts to, and this project has
you quantify, with real numbers, which one actually serves the spike
better and at what cost.

No real cluster, no third-party packages -- stdlib only.

Run it:

    python autoscaler_showdown.py traffic_trace_project.json
"""

import argparse
import json
import math
import sys


# ---------------------------------------------------------------------------
# TODO 1: hpa_style_desired_total
#
# Mirror HPA's real formula (Part 1 of the lesson), but applied to a
# utilization ratio instead of raw CPU%:
#
#     desired = ceil(current_committed * (utilization / target_utilization))
#
# Then clamp the result into [min_replicas, max_replicas] and return it.
# `utilization` is served/capacity for this tick (can exceed 1.0 if demand
# outstrips capacity -- that's fine, the formula still works the same way
# real HPA's utilization-based scaling does when a Deployment is deeply
# overloaded).
# ---------------------------------------------------------------------------
def hpa_style_desired_total(current_committed, utilization, target_utilization,
                             min_replicas, max_replicas):
    raise NotImplementedError("TODO 1: implement hpa_style_desired_total")


# ---------------------------------------------------------------------------
# TODO 2: queue_depth_desired_total
#
# A queue-depth-based custom scaler doesn't compare to current replica
# count at all -- it computes, directly, how many replicas would be needed
# to bring the CURRENT backlog down to the target backlog-per-replica:
#
#     desired = ceil(backlog_after / target_queue_depth_per_replica)
#
# Then clamp the result into [min_replicas, max_replicas] and return it.
# (If backlog_after is 0, this naturally computes down to min_replicas
# after clamping.)
# ---------------------------------------------------------------------------
def queue_depth_desired_total(backlog_after, target_queue_depth_per_replica,
                               min_replicas, max_replicas):
    raise NotImplementedError("TODO 2: implement queue_depth_desired_total")


# ---------------------------------------------------------------------------
# TODO 3: simulate
#
# Run the full per-tick simulation for ONE strategy ("hpa" or
# "queue_depth") against `trace` (the loaded config dict, with an
# "incoming_requests" list -- one integer per tick). Return a list of
# per-tick result dicts, one per tick, each with these keys: tick,
# incoming, backlog_before, capacity, served, backlog_after, utilization,
# replicas_ready, replicas_committed, action.
#
# State to track across ticks (initialize before the loop):
#   - replicas_ready = trace["min_replicas"]  (start at the floor)
#   - pending = []  (list of [ready_tick, count] pairs -- replicas ordered
#     but not yet booted)
#   - backlog = 0  (unserved requests carried into the next tick)
#
# For EACH tick (0-indexed, in order through trace["incoming_requests"]):
#
#   1. Land any pending replicas whose ready_tick <= this tick: for each
#      [ready_tick, count] in `pending` where ready_tick <= tick, add
#      `count` to replicas_ready and remove that entry from `pending`.
#   2. backlog_before = backlog (carried over from the previous tick).
#   3. demand = backlog_before + incoming_requests[tick]
#   4. capacity = replicas_ready * trace["capacity_per_replica"]
#   5. served = min(demand, capacity)
#   6. backlog_after = demand - served
#   7. utilization = (served / capacity) if capacity > 0 else 1.0
#   8. replicas_committed = replicas_ready + sum(count for _, count in pending)
#   9. Compute desired_total using the chosen strategy:
#        - "hpa": hpa_style_desired_total(replicas_committed, utilization,
#          trace["target_utilization"], trace["min_replicas"], trace["max_replicas"])
#        - "queue_depth": queue_depth_desired_total(backlog_after,
#          trace["target_queue_depth_per_replica"], trace["min_replicas"],
#          trace["max_replicas"])
#  10. If desired_total > replicas_committed: schedule
#      (desired_total - replicas_committed) new replicas -- append
#      [tick + trace["boot_lag_ticks"], desired_total - replicas_committed]
#      to `pending`. action = "SCALE_UP" (ordered now, not yet serving).
#      Update replicas_committed to desired_total for this tick's record.
#  11. Elif desired_total < replicas_ready: shrink running capacity
#      immediately (never cancel replicas already booting in `pending`):
#      replicas_ready = max(desired_total, trace["min_replicas"]).
#      action = "SCALE_DOWN". Recompute replicas_committed afterward.
#  12. Else: action = "NO_CHANGE".
#  13. backlog = backlog_after (carries into the next tick's backlog_before).
#  14. Append this tick's result dict to the results list, using the
#      values AS THEY STAND after this tick's scaling decision (replicas_ready
#      and replicas_committed reflect any change made in steps 10-11).
#
# Return the full list of per-tick result dicts.
# ---------------------------------------------------------------------------
def simulate(trace, strategy):
    raise NotImplementedError("TODO 3: implement simulate")


# ---------------------------------------------------------------------------
# TODO 4: compare_strategies
#
# Run simulate(trace, "hpa") and simulate(trace, "queue_depth") against the
# SAME trace, and return a dict shaped like:
#
#   {
#     "hpa": {
#       "results": [...],                  # the list simulate() returned
#       "total_backlog_ticks": int,        # sum of backlog_after, all ticks
#       "peak_backlog": int,               # max backlog_after, all ticks
#       "total_replica_ticks": int,        # sum of replicas_ready, all ticks
#     },
#     "queue_depth": { ...same three summary keys, computed the same way... }
#   }
#
# total_backlog_ticks is a proxy for cumulative queuing delay / SLA
# violation across the whole run (lower is better). peak_backlog is a
# proxy for the worst single moment of user-facing latency during the
# spike (lower is better). total_replica_ticks is a proxy for total
# compute cost paid across the whole run (lower is better, but not if it's
# bought by starving the other two numbers).
# ---------------------------------------------------------------------------
def compare_strategies(trace):
    raise NotImplementedError("TODO 4: implement compare_strategies")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
