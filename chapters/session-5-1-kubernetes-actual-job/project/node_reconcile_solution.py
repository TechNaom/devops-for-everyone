#!/usr/bin/env python3
"""
Session 5.1 Project (Pro path) -- Node-Aware Reconciliation Simulator (reference).

See scenario.md for the full walkthrough. This is the working reference
implementation referenced from solution.md.
"""

import random
import string

NODES = {
    "node-1": "healthy",
    "node-2": "healthy",
    "node-3": "healthy",
}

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
    """Return a list of node names whose status is 'healthy'."""
    return [name for name, status in nodes.items() if status == "healthy"]


def split_pods_by_node_health(pods, nodes):
    """
    Split `pods` into (still_running, evicted) based on whether each
    Pod's assigned node is healthy or down.
    """
    still_running = []
    evicted = []
    for pod in pods:
        if nodes.get(pod["node"]) == "healthy":
            still_running.append(pod)
        else:
            evicted.append(pod)
    return still_running, evicted


def pick_least_loaded_node(candidate_nodes, current_pods):
    """
    Return the node name (from candidate_nodes) with the fewest Pods
    currently assigned to it, breaking ties alphabetically.
    """
    load = {name: 0 for name in candidate_nodes}
    for pod in current_pods:
        if pod["node"] in load:
            load[pod["node"]] += 1
    # Sort by (load count, node name) so ties break alphabetically.
    return sorted(candidate_nodes, key=lambda n: (load[n], n))[0]


def reconcile_with_nodes(desired_replicas, pods, nodes):
    """
    Node-aware reconciliation: evict Pods on down nodes, then schedule
    replacements onto the least-loaded remaining healthy node, one at a
    time (recomputing load after each placement).
    """
    still_running, evicted = split_pods_by_node_health(pods, nodes)

    candidates = healthy_nodes(nodes)
    needed = desired_replicas - len(still_running)

    placed = []
    # Work off a growing copy so load recalculates after each placement.
    working_set = list(still_running)
    for _ in range(max(needed, 0)):
        target_node = pick_least_loaded_node(candidates, working_set)
        new_pod = {"id": generate_pod_id(), "node": target_node}
        placed.append(new_pod)
        working_set.append(new_pod)

    return {"evicted": evicted, "placed": placed}


def print_plan(plan):
    """Print the plan, separating evictions from new placements."""
    print("Node failure detected. Reconciliation plan:")
    for pod in plan["evicted"]:
        print(f"  - EVICT {pod['id']} (was on {pod['node']}, now unreachable)")
    for pod in plan["placed"]:
        print(f"  + PLACE {pod['id']} on {pod['node']}")


def main():
    random.seed(7)  # deterministic output for repeated runs

    print("Before failure: all nodes healthy, desired state matches actual state.\n")

    nodes = dict(NODES)
    nodes["node-2"] = "down"
    print("*** node-2 has gone dark (heartbeat missed, marked NotReady) ***\n")

    plan = reconcile_with_nodes(DESIRED_REPLICAS, PODS, nodes)
    print_plan(plan)


if __name__ == "__main__":
    main()
