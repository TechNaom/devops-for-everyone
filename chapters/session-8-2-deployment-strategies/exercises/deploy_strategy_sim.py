#!/usr/bin/env python3
"""
Deployment Strategy Simulator -- Session 8.2, Deployment Strategies.

CD (Session 8.1) decided an artifact is ready to release. This script
answers the next question: HOW does traffic actually move from the old
version to the new one? It simulates the step-by-step instance/traffic
state for the three strategies this session covers -- rolling, blue-green,
and canary -- against a given fleet size, so you can see concretely what
each strategy trades off: blast radius, infrastructure cost, and rollback
speed.

Run it:

    python deploy_strategy_sim.py rolling <total_instances> <steps>
    python deploy_strategy_sim.py blue-green <total_instances>
    python deploy_strategy_sim.py canary <total_instances> <steps>

Or against a named example service profile:

    python deploy_strategy_sim.py --profile <name>

Examples:

    python deploy_strategy_sim.py rolling 10 5
    python deploy_strategy_sim.py blue-green 6
    python deploy_strategy_sim.py canary 20 4
    python deploy_strategy_sim.py --profile model-serving-gpu
"""

import json
import sys
import argparse
import os

PROFILES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "service_profiles.json")


def load_profiles(path=PROFILES_PATH):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: generate_rolling_steps
#
# Simulate a rolling deployment: replace instances with NEW one batch at a
# time, left to right, until every instance is NEW.
#
# Return a list of step dicts, one per step:
#   {"step": i, "instances": ["OLD", "NEW", ...], "old_count": n, "new_count": n}
#
# Step 0 is the STARTING state -- all OLD, included so the report can show
# the "before" state explicitly. Then produce `num_steps` more steps, each
# replacing one more batch of instances with "NEW".
#
# To split `total_instances` into `num_steps` batches as evenly as
# possible (any remainder going to the earlier batches):
#
#   base, remainder = divmod(total_instances, num_steps)
#   batch_sizes = [base + 1 if i < remainder else base for i in range(num_steps)]
#
# Walk through `batch_sizes`, converting that many more OLD instances (in
# order) to NEW at each step, and record the resulting state.
#
# Why this matters (Sub-topic 1): every intermediate step has SOME
# instances OLD and SOME NEW, serving traffic simultaneously -- that
# mixed-version window is the core risk this strategy carries.
# ---------------------------------------------------------------------------
def generate_rolling_steps(total_instances, num_steps):
    raise NotImplementedError("TODO 1: implement generate_rolling_steps")


# ---------------------------------------------------------------------------
# TODO 2: generate_blue_green_steps
#
# Simulate a blue-green deployment: a full second ("green") environment is
# provisioned alongside the current ("blue") one, warmed up, then traffic
# cuts over all at once. Blue is kept briefly for instant rollback, then
# torn down.
#
# Return a list of exactly 3 phase dicts, in this order:
#
#   1. "provision (green warming up)"
#        blue_count = total_instances, green_count = total_instances,
#        traffic_to_new_pct = 0, infra_cost_multiplier = 2.0
#   2. "cutover (instant switch)"
#        blue_count = total_instances, green_count = total_instances,
#        traffic_to_new_pct = 100, infra_cost_multiplier = 2.0
#   3. "teardown (blue released)"
#        blue_count = 0, green_count = total_instances,
#        traffic_to_new_pct = 100, infra_cost_multiplier = 1.0
#
# Each dict's keys: "phase", "blue_count", "green_count",
# "traffic_to_new_pct", "infra_cost_multiplier".
#
# Why this matters (Sub-topic 2): notice infra_cost_multiplier is 2.0 for
# BOTH of the first two phases -- that's the real cost of blue-green, and
# for a GPU-backed model-serving fleet that's 2x GPU allocation, not just
# 2x cheap stateless containers.
# ---------------------------------------------------------------------------
def generate_blue_green_steps(total_instances):
    raise NotImplementedError("TODO 2: implement generate_blue_green_steps")


# ---------------------------------------------------------------------------
# TODO 3: generate_canary_steps
#
# Simulate a canary deployment: route a small, growing percentage of
# traffic to the new version, watching metrics between steps.
#
# Percentages ramp on a QUADRATIC curve, not a linear one -- so the blast
# radius starts small and grows faster only once earlier steps have
# already been observed:
#
#   pct_i = round(100 * i^2 / num_steps^2)   for step i = 1 .. num_steps
#
# Clamp every intermediate step's percentage into [1, 99] (a canary step
# should never show 0% or 100% except the very last one). The FINAL step
# (i == num_steps) is always forced to exactly 100%, regardless of the
# formula.
#
# For each step, also compute:
#   new_count = round(total_instances * pct / 100)
#   old_count = total_instances - new_count
#
# Return a list of step dicts:
#   {"step": i, "pct_new": pct, "new_count": n, "old_count": n}
#
# Why this matters (Sub-topic 3): canary's whole value is that a bad
# version only ever reaches a SMALL slice of traffic before being caught
# -- but only if something is actually watching metrics between each step
# above and deciding whether to advance.
# ---------------------------------------------------------------------------
def generate_canary_steps(total_instances, num_steps):
    raise NotImplementedError("TODO 3: implement generate_canary_steps")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def render_bar(new_count, total, width=30):
    filled = round(width * new_count / total) if total else 0
    return "#" * filled + "." * (width - filled)


def print_rolling_report(total_instances, num_steps):
    steps = generate_rolling_steps(total_instances, num_steps)
    print(f"Strategy: ROLLING  |  {total_instances} instances  |  {num_steps} steps")
    print("=" * 60)
    for s in steps:
        state = " ".join(s["instances"])
        mixed = " <-- OLD and NEW serving simultaneously" if 0 < s["new_count"] < total_instances else ""
        print(f"Step {s['step']}: [{state}]  (old={s['old_count']}, new={s['new_count']}){mixed}")
    print()
    print("Trade-off: no doubled infrastructure (pods replaced in place), but")
    print("there is a window -- every step above except the first and last --")
    print("where OLD and NEW are both serving traffic at once, and rollback")
    print("is not instant: reverting also happens pod by pod.")


def print_blue_green_report(total_instances):
    phases = generate_blue_green_steps(total_instances)
    print(f"Strategy: BLUE-GREEN  |  {total_instances} instances per environment")
    print("=" * 60)
    for p in phases:
        print(f"{p['phase']:32s} blue={p['blue_count']:>3d}  green={p['green_count']:>3d}  "
              f"traffic->new={p['traffic_to_new_pct']:>3d}%  infra_cost={p['infra_cost_multiplier']}x")
    print()
    print("Trade-off: zero mixed-version window and instant rollback (switch")
    print("back to blue), but infrastructure cost doubles during the")
    print("provision/cutover phases -- for GPU-backed model serving, that's")
    print("2x GPU allocation, expensive and quota-constrained, plus warm-up")
    print("time for green before cutover can even happen.")


def print_canary_report(total_instances, num_steps):
    steps = generate_canary_steps(total_instances, num_steps)
    print(f"Strategy: CANARY  |  {total_instances} instances  |  {num_steps} steps")
    print("=" * 60)
    for s in steps:
        bar = render_bar(s["new_count"], total_instances)
        print(f"Step {s['step']}: {s['pct_new']:>3d}% new  [{bar}]  (old={s['old_count']}, new={s['new_count']})"
              f"  <-- watch metrics before advancing")
    print()
    print("Trade-off: smallest blast radius of the three -- a bad version")
    print("only ever reaches a small slice of traffic before it's caught --")
    print("but it needs real traffic-splitting infrastructure and, critically,")
    print("good metrics between steps. Without a real signal to decide")
    print("'advance or roll back', canary is just a slower rolling deployment")
    print("with extra steps and false confidence.")


def main():
    parser = argparse.ArgumentParser(description="Simulate deployment strategy steps.")
    parser.add_argument("strategy", nargs="?", choices=["rolling", "blue-green", "canary"],
                         help="rolling, blue-green, or canary")
    parser.add_argument("total_instances", nargs="?", type=int, help="total instance/replica count")
    parser.add_argument("steps", nargs="?", type=int, help="number of steps (ignored for blue-green)")
    parser.add_argument("--profile", help="load strategy/instances/steps from service_profiles.json")
    args = parser.parse_args()

    if args.profile:
        profiles = load_profiles()
        if args.profile not in profiles:
            print(f"Unknown profile '{args.profile}'. Known profiles: {', '.join(profiles)}")
            return 1
        profile = profiles[args.profile]
        strategy = profile["strategy"]
        total_instances = profile["total_instances"]
        steps = profile.get("steps", 4)
        print(f"Profile: {args.profile} -- {profile['description']}")
        print()
    else:
        if not args.strategy or not args.total_instances:
            parser.print_help()
            return 1
        strategy = args.strategy
        total_instances = args.total_instances
        steps = args.steps or 4

    if strategy == "rolling":
        print_rolling_report(total_instances, steps)
    elif strategy == "blue-green":
        print_blue_green_report(total_instances)
    elif strategy == "canary":
        print_canary_report(total_instances, steps)
    else:
        print(f"Unknown strategy '{strategy}'")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
