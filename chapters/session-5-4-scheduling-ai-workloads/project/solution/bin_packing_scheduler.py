#!/usr/bin/env python3
"""
Bin-Packing Scheduler Extension -- Session 5.4 Project (Pro path).
Reference solution.

See the project starter at
chapters/session-5-4-scheduling-ai-workloads/project/bin_packing_scheduler.py
for the full docstring explaining what this simulates and why.

Run it:

    python bin_packing_scheduler.py cluster_data_project.json
"""

import argparse
import json
import sys


def node_has_capacity(node, pod):
    return (
        node["cpu"] >= pod["cpu"]
        and node["memory_gi"] >= pod["memory_gi"]
        and node["gpu"] >= pod["gpu"]
    )


def allocate(node, pod):
    node["cpu"] -= pod["cpu"]
    node["memory_gi"] -= pod["memory_gi"]
    node["gpu"] -= pod["gpu"]


def find_first_fit_node(nodes, pod):
    for node in nodes:
        if node_has_capacity(node, pod):
            return node
    return None


def schedule_naive(nodes, pods):
    results = []
    for pod in pods:
        node = find_first_fit_node(nodes, pod)
        if node is not None:
            allocate(node, pod)
            results.append((pod, node["name"]))
        else:
            results.append((pod, None))
    return results


def pod_size(pod):
    """Overall 'bigness' of a pod's request, weighted onto a comparable scale."""
    return pod["cpu"] + (pod["memory_gi"] / 4) + (pod["gpu"] * 10)


def sort_pods_by_size_desc(pods):
    """New list, largest pod_size first (best-fit-DECREASING)."""
    return sorted(pods, key=pod_size, reverse=True)


def find_best_fit_node(nodes, pod):
    """Among nodes with capacity, the one left with the LEAST leftover room."""
    candidates = [node for node in nodes if node_has_capacity(node, pod)]
    if not candidates:
        return None

    def leftover(node):
        return (node["cpu"] - pod["cpu"]) + ((node["memory_gi"] - pod["memory_gi"]) / 4)

    return min(candidates, key=leftover)


def schedule_pods_bin_packed(nodes, pods):
    """Sort pods largest-first, then best-fit (tightest leftover) placement."""
    results = []
    for pod in sort_pods_by_size_desc(pods):
        node = find_best_fit_node(nodes, pod)
        if node is not None:
            allocate(node, pod)
            results.append((pod, node["name"]))
        else:
            results.append((pod, None))
    return results


# ---------------------------------------------------------------------------
# Everything below this line is identical to the project starter.
# ---------------------------------------------------------------------------

def load_cluster(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    nodes = [dict(n) for n in data["nodes"]]
    pods = [dict(p) for p in data["pods"]]
    return nodes, pods


def nodes_in_use(results):
    return sorted({node_name for _, node_name in results if node_name is not None})


def print_comparison(nodes_meta, naive_results, packed_results):
    total_nodes = len(nodes_meta)

    print("Naive first-fit (arrival order) placement")
    print("=" * 45)
    for pod, node_name in naive_results:
        dest = node_name if node_name is not None else "PENDING"
        print(f"  {pod['name']:<10} -> {dest}")
    naive_used = nodes_in_use(naive_results)
    print(f"  Nodes in use: {len(naive_used)} of {total_nodes}  {naive_used}")

    print("\nBin-packed (best-fit-decreasing) placement")
    print("=" * 45)
    for pod, node_name in packed_results:
        dest = node_name if node_name is not None else "PENDING"
        print(f"  {pod['name']:<10} -> {dest}")
    packed_used = nodes_in_use(packed_results)
    print(f"  Nodes in use: {len(packed_used)} of {total_nodes}  {packed_used}")

    freed = len(naive_used) - len(packed_used)
    print("\nSummary")
    print("-" * 45)
    if freed > 0:
        print(f"  Bin-packing consolidated the same workload onto "
              f"{freed} fewer node(s) than naive first-fit.")
        print("  Nodes with ZERO pods after bin-packing are real "
              "scale-down candidates.")
    else:
        print("  Bin-packing used the same number of nodes as naive "
              "first-fit for this workload.")


def main():
    parser = argparse.ArgumentParser(description="Bin-packing scheduler extension")
    parser.add_argument("cluster_file", help="Path to a cluster_data_project.json file")
    args = parser.parse_args()

    naive_nodes, naive_pods = load_cluster(args.cluster_file)
    packed_nodes, packed_pods = load_cluster(args.cluster_file)
    nodes_meta, _ = load_cluster(args.cluster_file)

    naive_results = schedule_naive(naive_nodes, naive_pods)
    packed_results = schedule_pods_bin_packed(packed_nodes, packed_pods)

    print_comparison(nodes_meta, naive_results, packed_results)


if __name__ == "__main__":
    sys.exit(main())
