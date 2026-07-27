#!/usr/bin/env python3
"""
Simplified Scheduler Simulator -- Session 5.4, Scheduling AI Workloads.
Reference solution.

See the exercise scaffold at
codebase/exercises/week-05/session-5.4/scheduler_sim.py for the full
docstring explaining what this simulates and why.

Run it:

    python scheduler_sim.py cluster_data.json
"""

import argparse
import json
import sys


def node_has_capacity(node, pod):
    """True if `node` has enough free cpu, memory_gi, AND gpu for `pod`.

    GPUs are whole, indivisible units in this simulation (matching how
    Kubernetes treats nvidia.com/gpu as an extended, non-fractional
    resource by default) -- a plain >= comparison on node["gpu"] already
    enforces that: a pod needing 1 GPU can only fit a node with >= 1 FULL
    GPU free of its own, never a combination of partial GPUs from several
    nodes.
    """
    return (
        node["cpu"] >= pod["cpu"]
        and node["memory_gi"] >= pod["memory_gi"]
        and node["gpu"] >= pod["gpu"]
    )


def allocate(node, pod):
    """Deduct pod's resource requests from node's remaining capacity, in place."""
    node["cpu"] -= pod["cpu"]
    node["memory_gi"] -= pod["memory_gi"]
    node["gpu"] -= pod["gpu"]


def find_node_for_pod(nodes, pod):
    """Return the first node (in list order) with enough capacity for pod, or None."""
    for node in nodes:
        if node_has_capacity(node, pod):
            return node
    return None


def schedule_pods(nodes, pods):
    """
    Schedule every pod in `pods`, in order, first-fit, against `nodes`.

    Returns a list of (pod, node_name_or_None) tuples, one per pod, in the
    same order as `pods`. Nodes' remaining capacity is mutated as pods are
    placed, so later pods see the reduced capacity left behind by earlier
    ones -- exactly like a real scheduler processing a queue of Pods one
    at a time against a cluster whose free capacity keeps shrinking.
    """
    results = []
    for pod in pods:
        node = find_node_for_pod(nodes, pod)
        if node is not None:
            allocate(node, pod)
            results.append((pod, node["name"]))
        else:
            results.append((pod, None))
    return results


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise scaffold.
# ---------------------------------------------------------------------------

def load_cluster(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    nodes = [dict(n) for n in data["nodes"]]
    pods = [dict(p) for p in data["pods"]]
    return nodes, pods


def print_report(nodes_original, results):
    print("Scheduling report")
    print("=" * 40)
    scheduled = sum(1 for _, node_name in results if node_name is not None)
    pending = len(results) - scheduled
    for pod, node_name in results:
        gpu_note = f", gpu={pod['gpu']}" if pod["gpu"] else ""
        if node_name is not None:
            print(f"  [SCHEDULED] {pod['name']:<18} -> {node_name:<12} "
                  f"(cpu={pod['cpu']}, mem={pod['memory_gi']}Gi{gpu_note})")
        else:
            print(f"  [PENDING]   {pod['name']:<18} -> (no eligible node) "
                  f"(cpu={pod['cpu']}, mem={pod['memory_gi']}Gi{gpu_note})")
    print("-" * 40)
    print(f"  Total: {len(results)}  |  Scheduled: {scheduled}  |  Pending: {pending}")

    print("\nOriginal cluster capacity:")
    for node in nodes_original:
        print(f"  {node['name']:<12} cpu={node['cpu']:<5} "
              f"memory_gi={node['memory_gi']:<5} gpu={node['gpu']}")


def main():
    parser = argparse.ArgumentParser(description="Simplified Kubernetes scheduler simulator")
    parser.add_argument("cluster_file", help="Path to a cluster_data.json file")
    args = parser.parse_args()

    nodes, pods = load_cluster(args.cluster_file)
    nodes_original = [dict(n) for n in nodes]

    results = schedule_pods(nodes, pods)
    print_report(nodes_original, results)


if __name__ == "__main__":
    sys.exit(main())
