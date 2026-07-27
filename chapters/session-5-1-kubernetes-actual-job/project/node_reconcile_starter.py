#!/usr/bin/env python3
"""
Session 5.1 Project (Pro path) -- Node-Aware Reconciliation Simulator.

Extends the Core exercise's flat replica-count reconciliation with a
second axis: PLACEMENT. Pods run on specific simulated nodes, and a node
can go down independently of any individual Pod being reported unhealthy.
Your reconciler has to (1) detect which Pods are affected when a node
goes dark, (2) evict them, and (3) reschedule replacements onto the
remaining healthy nodes only -- using simple least-loaded placement.

Standard library only. Run with:

    python node_reconcile_starter.py

See scenario.md for the full walkthrough of what you're building.
"""

import random
import string

# --- Cluster state, as described in scenario.md ---------------------------

NODES = {
    "node-1": "healthy",
    "node-2": "healthy",
    "node-3": "healthy",
}

# Pod -> node assignment, before any failure.
PODS = [
    {"id": "webapp-a1", "node": "node-1"},
    {"id": "webapp-b2", "node": "node-1"},
    {"id": "webapp-c3", "node": "node-2"},
    {"id": "webapp-d4", "node": "node-2"},
    {"id": "webapp-e5", "node": "node-3"},
]

DESIRED_REPLICAS = 5


def generate_pod_id(prefix="webapp"):
    """Return a plausible new Pod ID, e.g. 'webapp-x7q2p'."""
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
    return f"{prefix}-{suffix}"


def healthy_nodes(nodes):
    """
    TODO: Return a list of node names whose status is "healthy",
    from the `nodes` dict (name -> "healthy"/"down").
    """
    raise NotImplementedError("healthy_nodes is not implemented yet")


def split_pods_by_node_health(pods, nodes):
    """
    TODO: Split `pods` (list of {"id", "node"} dicts) into two lists:
    (still_running, evicted).

    A Pod belongs in `evicted` if the node it's assigned to is "down" in
    `nodes` -- it should NOT be counted as part of actual state anymore,
    even though nobody reported that specific Pod as crashed. A Pod
    belongs in `still_running` if its node is "healthy".

    Return: (still_running, evicted) -- both lists of the same
    {"id", "node"} dicts, just partitioned.
    """
    raise NotImplementedError("split_pods_by_node_health is not implemented yet")


def pick_least_loaded_node(candidate_nodes, current_pods):
    """
    TODO: Given a list of candidate healthy node names and the current
    list of still-running Pods (each a {"id", "node"} dict), return the
    node name with the fewest Pods currently assigned to it. Break ties
    by picking the alphabetically-first node name.
    """
    raise NotImplementedError("pick_least_loaded_node is not implemented yet")


def reconcile_with_nodes(desired_replicas, pods, nodes):
    """
    TODO: Node-aware reconciliation. Using the helpers above:

      1. Split `pods` into still_running vs. evicted, based on node health.
      2. Compute how many replacements are needed: desired_replicas minus
         len(still_running). (Assume this is always >= 0 for this
         exercise -- you're not handling a simultaneous scale-down here.)
      3. For each replacement needed, generate a new Pod id and place it
         on the current least-loaded healthy node (recompute load after
         each placement, so two replacements in a row don't both land on
         the same node if it's no longer the least loaded after the
         first one).
      4. Return a plan dict:
            {
                "evicted": [pod dicts that were evicted],
                "placed": [{"id": ..., "node": ...} for each new Pod],
            }
    """
    raise NotImplementedError("reconcile_with_nodes is not implemented yet")


def print_plan(plan):
    """
    TODO: Print the plan clearly, separating evictions from new
    placements, e.g.:

        Node failure detected. Reconciliation plan:
          - EVICT webapp-c3 (was on node-2, now unreachable)
          - EVICT webapp-d4 (was on node-2, now unreachable)
          + PLACE webapp-<id> on node-3
          + PLACE webapp-<id> on node-1
    """
    raise NotImplementedError("print_plan is not implemented yet")


def main():
    random.seed(7)  # deterministic output for repeated runs

    print("Before failure: all nodes healthy, desired state matches actual state.\n")

    # Simulate node-2 going down.
    nodes = dict(NODES)
    nodes["node-2"] = "down"
    print("*** node-2 has gone dark (heartbeat missed, marked NotReady) ***\n")

    plan = reconcile_with_nodes(DESIRED_REPLICAS, PODS, nodes)
    print_plan(plan)


if __name__ == "__main__":
    main()
