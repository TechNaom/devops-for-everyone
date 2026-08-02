#!/usr/bin/env python3
"""
Deployment Strategy Simulator -- Session 8.2, Deployment Strategies -- reference solution.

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


def generate_rolling_steps(total_instances, num_steps):
    """
    Simulate a rolling deployment: replace instances with NEW one batch at
    a time, left to right, until every instance is NEW.

    Returns a list of step dicts, one per step, each:
        {"step": i, "instances": ["OLD", "NEW", ...], "old_count": n, "new_count": n}

    Step 0 (the starting state, all OLD) is included as step 0 so the
    report can show the "before" state explicitly.
    """
    if num_steps < 1:
        raise ValueError("num_steps must be >= 1")

    steps = []
    instances = ["OLD"] * total_instances
    steps.append({
        "step": 0,
        "instances": list(instances),
        "old_count": total_instances,
        "new_count": 0,
    })

    # Split total_instances into num_steps batches, as evenly as possible,
    # with any remainder going to the earlier batches.
    base, remainder = divmod(total_instances, num_steps)
    batch_sizes = [base + 1 if i < remainder else base for i in range(num_steps)]

    replaced = 0
    for i, batch_size in enumerate(batch_sizes, start=1):
        for j in range(replaced, min(replaced + batch_size, total_instances)):
            instances[j] = "NEW"
        replaced += batch_size
        new_count = instances.count("NEW")
        steps.append({
            "step": i,
            "instances": list(instances),
            "old_count": total_instances - new_count,
            "new_count": new_count,
        })

    return steps


def generate_blue_green_steps(total_instances):
    """
    Simulate a blue-green deployment: a full second ("green") environment
    is provisioned alongside the current ("blue") one, warmed up, then
    traffic cuts over all at once. Blue is kept briefly for instant
    rollback, then torn down.

    Returns a list of 3 phase dicts:
        {"phase": name, "blue_count": n, "green_count": n,
         "traffic_to_new_pct": pct, "infra_cost_multiplier": x}
    """
    if total_instances < 1:
        raise ValueError("total_instances must be >= 1")

    return [
        {
            "phase": "provision (green warming up)",
            "blue_count": total_instances,
            "green_count": total_instances,
            "traffic_to_new_pct": 0,
            "infra_cost_multiplier": 2.0,
        },
        {
            "phase": "cutover (instant switch)",
            "blue_count": total_instances,
            "green_count": total_instances,
            "traffic_to_new_pct": 100,
            "infra_cost_multiplier": 2.0,
        },
        {
            "phase": "teardown (blue released)",
            "blue_count": 0,
            "green_count": total_instances,
            "traffic_to_new_pct": 100,
            "infra_cost_multiplier": 1.0,
        },
    ]


def generate_canary_steps(total_instances, num_steps):
    """
    Simulate a canary deployment: route a small, growing percentage of
    traffic to the new version, watching metrics between steps.

    Percentages ramp on a quadratic curve -- pct_i = round(100 * i^2 /
    num_steps^2) -- so the blast radius starts small and grows faster only
    once earlier steps have already been observed, rather than linear
    even-sized jumps. The final step is always forced to exactly 100%.

    Returns a list of step dicts:
        {"step": i, "pct_new": pct, "new_count": n, "old_count": n}
    """
    if num_steps < 1:
        raise ValueError("num_steps must be >= 1")
    if total_instances < 1:
        raise ValueError("total_instances must be >= 1")

    steps = []
    for i in range(1, num_steps + 1):
        if i == num_steps:
            pct = 100
        else:
            pct = round(100 * (i ** 2) / (num_steps ** 2))
            pct = max(1, min(pct, 99))  # keep intermediate steps a real canary, not 0% or 100%
        new_count = round(total_instances * pct / 100)
        old_count = total_instances - new_count
        steps.append({
            "step": i,
            "pct_new": pct,
            "new_count": new_count,
            "old_count": old_count,
        })

    return steps


# ---------------------------------------------------------------------------
# Reporting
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
