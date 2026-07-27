#!/usr/bin/env python3
"""
Bin-Packing Scheduler Extension -- Session 5.4 Project (Pro path).

Extends the Core exercise's simplified scheduler
(codebase/exercises/week-05/session-5.4/scheduler_sim.py) with a real
scheduling consideration that "just place it on the first node with room"
completely ignores: WHICH eligible node you pick matters, if your goal is
to consolidate workloads onto the fewest possible nodes so idle nodes can
actually be scaled down. This is a genuine cost-relevant scheduling
concern in real clusters (Week 11's FinOps content picks this exact thread
back up from a cost angle) -- a Pod scattered thinly across every node in
the cluster means NO node is ever fully idle, so nothing can be safely
turned off, even if the cluster is running at 30% overall utilization.

This script first runs a NAIVE first-fit scheduler (process Pods in
arrival order, place each on the first node with room -- identical in
spirit to the Core exercise) as a baseline, then asks you to implement a
BIN-PACKING variant: sort Pods largest-first, and place each on whichever
eligible node would be left with the LEAST leftover capacity (a "best
fit" -- pack tightly instead of spreading out).

No real cluster, no third-party packages -- stdlib only.

Run it:

    python bin_packing_scheduler.py cluster_data_project.json
"""

import argparse
import json
import sys


# ---------------------------------------------------------------------------
# Shared helpers (same idea as the Core exercise -- not TODOs).
# ---------------------------------------------------------------------------

def node_has_capacity(node, pod):
    """True if node has enough free cpu, memory_gi, AND gpu for pod."""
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


def find_first_fit_node(nodes, pod):
    """Naive baseline: first node in list order with enough capacity, or None."""
    for node in nodes:
        if node_has_capacity(node, pod):
            return node
    return None


def schedule_naive(nodes, pods):
    """Baseline: process pods in arrival (input) order, first-fit placement."""
    results = []
    for pod in pods:
        node = find_first_fit_node(nodes, pod)
        if node is not None:
            allocate(node, pod)
            results.append((pod, node["name"]))
        else:
            results.append((pod, None))
    return results


# ---------------------------------------------------------------------------
# TODO 1: pod_size
#
# Return a single number representing how "big" a pod's overall resource
# request is, used to decide placement order. Use:
#
#     pod["cpu"] + (pod["memory_gi"] / 4) + (pod["gpu"] * 10)
#
# (Memory is divided by 4 and GPU multiplied by 10 purely so all three
# resources contribute on a roughly comparable scale for THIS exercise's
# sample data -- a real bin-packing scheduler would tune these weights
# against real cluster resource ratios.)
# ---------------------------------------------------------------------------
def pod_size(pod):
    raise NotImplementedError("TODO 1: implement pod_size")


# ---------------------------------------------------------------------------
# TODO 2: sort_pods_by_size_desc
#
# Return a NEW list containing all of `pods`, sorted by pod_size(pod) in
# DESCENDING order (largest pod first). This is the "decreasing" half of
# the classic best-fit-decreasing bin-packing heuristic: placing the
# biggest, hardest-to-fit items first, while the most room is still
# available, tends to leave fewer awkward gaps than placing small items
# first and hoping the big ones fit in whatever's left.
# ---------------------------------------------------------------------------
def sort_pods_by_size_desc(pods):
    raise NotImplementedError("TODO 2: implement sort_pods_by_size_desc")


# ---------------------------------------------------------------------------
# TODO 3: find_best_fit_node
#
# Given `nodes` and a single `pod`, return whichever node -- AMONG THOSE
# WITH ENOUGH CAPACITY (use node_has_capacity) -- would be left with the
# LEAST leftover capacity after placing this pod on it. Return None if no
# node has capacity at all.
#
# "Leftover capacity" for a candidate node, if this pod were placed on it,
# is:
#
#     (node["cpu"] - pod["cpu"]) + ((node["memory_gi"] - pod["memory_gi"]) / 4)
#
# (Ignore gpu in the leftover calculation -- none of this project's sample
# pods request one; the weighting mirrors pod_size's scale.)
#
# This is "best fit": pack the pod as TIGHTLY as possible into a node that
# can take it, rather than the Core exercise's "first fit" (take whichever
# eligible node comes first in list order, regardless of how much of it
# ends up wasted).
# ---------------------------------------------------------------------------
def find_best_fit_node(nodes, pod):
    raise NotImplementedError("TODO 3: implement find_best_fit_node")


# ---------------------------------------------------------------------------
# TODO 4: schedule_pods_bin_packed
#
# Given `nodes` and `pods`:
#   1. Sort pods with sort_pods_by_size_desc.
#   2. For each pod (in that sorted order), use find_best_fit_node to find
#      a node. If found: allocate(node, pod), record (pod, node["name"]).
#      If not found: record (pod, None) -- Pending, same as the Core
#      exercise.
#
# Return the list of (pod, node_name_or_None) tuples, in the SORTED order
# you processed them in (not necessarily the original input order).
# ---------------------------------------------------------------------------
def schedule_pods_bin_packed(nodes, pods):
    raise NotImplementedError("TODO 4: implement schedule_pods_bin_packed")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def load_cluster(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    nodes = [dict(n) for n in data["nodes"]]
    pods = [dict(p) for p in data["pods"]]
    return nodes, pods


def nodes_in_use(results):
    """Distinct node names that ended up hosting at least one pod."""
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
