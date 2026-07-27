#!/usr/bin/env python3
"""
Session 5.1 Exercise -- Reconciliation Loop Simulator (starter).

Simulates the core mechanism this chapter is about: given a DESIRED state
(a replica count) and an ACTUAL state (a list of currently-running
simulated Pod IDs), compute the diff and print exactly what a real
Kubernetes controller would do to close the gap -- start N Pods, stop N
Pods, or do nothing at all if actual already matches desired.

Standard library only. No cluster, no network calls -- just run:

    python reconcile.py

Fill in the TODOs below.
"""

import random
import string


def generate_pod_id(prefix="webapp"):
    """
    TODO: Return a plausible new Pod ID string, e.g. "webapp-x7q2p".

    A real cluster generates something like `webapp-7f9d4c9c5b-x2j4p`
    (deployment name + ReplicaSet hash + random suffix) -- you don't need
    to match that exactly, any short unique-looking suffix is fine.
    """
    # TODO: build and return a pod id using `prefix` and a random suffix
    raise NotImplementedError("generate_pod_id is not implemented yet")


def reconcile(desired_replicas, actual_pods):
    """
    TODO: Compare desired_replicas against len(actual_pods) and return a
    "plan" dict describing what a controller would do next:

        {
            "gap": <int, positive if short, negative if over, 0 if matched>,
            "start": [<new pod id>, ...],   # pods to start, if short
            "stop": [<existing pod id>, ...],  # pods to stop, if over
        }

    Rules:
      - If len(actual_pods) < desired_replicas: the plan should include
        enough new pod IDs (via generate_pod_id) in "start" to make up the
        difference. "stop" should be empty.
      - If len(actual_pods) > desired_replicas: the plan should include
        the *last* N pods from actual_pods (in the order given) in "stop"
        to bring the count down to desired_replicas. "start" should be
        empty.
      - If they're equal: both "start" and "stop" should be empty, and
        "gap" should be 0.
    """
    # TODO: implement the comparison and build the plan dict described above
    raise NotImplementedError("reconcile is not implemented yet")


def print_plan(desired_replicas, actual_pods, plan):
    """
    TODO: Print the plan in a human-readable way. Something like:

        Desired replicas: 5
        Actual pods:      ['webapp-a1', 'webapp-b2', 'webapp-c3']
        Gap detected: 2 short of desired state.
        Reconciliation actions:
          + START webapp-<id>
          + START webapp-<id>

    Or, if there's nothing to do:

        Desired replicas: 3
        Actual pods:      ['webapp-a1', 'webapp-b2', 'webapp-c3']
        Actual state already matches desired state -- no action needed.
    """
    # TODO: implement the printing described above
    raise NotImplementedError("print_plan is not implemented yet")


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
