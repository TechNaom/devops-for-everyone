#!/usr/bin/env python3
"""
Session 5.1 Solution -- Reconciliation Loop Simulator (reference).

Simulates the core mechanism this chapter is about: given a DESIRED state
(a replica count) and an ACTUAL state (a list of currently-running
simulated Pod IDs), compute the diff and print exactly what a real
Kubernetes controller would do to close the gap -- start N Pods, stop N
Pods, or do nothing at all if actual already matches desired.

Standard library only. No cluster, no network calls -- just run:

    python reconcile.py
"""

import random
import string


def generate_pod_id(prefix="webapp"):
    """Return a plausible new Pod ID, e.g. 'webapp-x7q2p'."""
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
    return f"{prefix}-{suffix}"


def reconcile(desired_replicas, actual_pods):
    """
    Compare desired_replicas against len(actual_pods) and return a plan
    describing what a controller would do next.

    Returns:
        {
            "gap": int,       # positive if short, negative if over, 0 if matched
            "start": [str],   # new pod ids to start
            "stop": [str],    # existing pod ids to stop
        }
    """
    actual_count = len(actual_pods)
    gap = desired_replicas - actual_count

    plan = {"gap": gap, "start": [], "stop": []}

    if gap > 0:
        # Short of desired state: start `gap` new pods.
        plan["start"] = [generate_pod_id() for _ in range(gap)]
    elif gap < 0:
        # Over desired state: stop the last `abs(gap)` pods.
        surplus = -gap
        plan["stop"] = list(actual_pods[-surplus:])
    # gap == 0: nothing to do, start/stop stay empty.

    return plan


def print_plan(desired_replicas, actual_pods, plan):
    """Print the plan in a human-readable way."""
    print(f"Desired replicas: {desired_replicas}")
    print(f"Actual pods:      {actual_pods}")

    gap = plan["gap"]
    if gap == 0:
        print("Actual state already matches desired state -- no action needed.")
        return

    if gap > 0:
        print(f"Gap detected: {gap} short of desired state.")
    else:
        print(f"Gap detected: {-gap} over desired state.")

    print("Reconciliation actions:")
    for pod_id in plan["start"]:
        print(f"  + START {pod_id}")
    for pod_id in plan["stop"]:
        print(f"  - STOP  {pod_id}")


def run_scenario(name, desired_replicas, actual_pods):
    print(f"=== Scenario: {name} (desired={desired_replicas}, actual={len(actual_pods)}) ===")
    plan = reconcile(desired_replicas, actual_pods)
    print_plan(desired_replicas, actual_pods, plan)
    print()


def main():
    random.seed(42)  # deterministic output for repeated runs

    # Scenario 1: scale-up -- someone raised the desired replica count.
    run_scenario(
        "scale-up",
        desired_replicas=5,
        actual_pods=["webapp-a1", "webapp-b2", "webapp-c3"],
    )

    # Scenario 2: scale-down -- someone lowered the desired replica count.
    run_scenario(
        "scale-down",
        desired_replicas=2,
        actual_pods=["webapp-a1", "webapp-b2", "webapp-c3", "webapp-d4"],
    )

    # Scenario 3: self-healing -- desired state never changed, but a Pod
    # crashed (it's simply missing from actual_pods now).
    run_scenario(
        "self-heal after crash",
        desired_replicas=3,
        actual_pods=["webapp-a1", "webapp-c3"],  # webapp-b2 crashed
    )

    # Scenario 4: already matched -- the normal, boring case.
    run_scenario(
        "already matched",
        desired_replicas=3,
        actual_pods=["webapp-a1", "webapp-b2", "webapp-c3"],
    )


if __name__ == "__main__":
    main()
