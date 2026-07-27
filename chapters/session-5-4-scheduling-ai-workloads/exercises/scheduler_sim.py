#!/usr/bin/env python3
"""
Simplified Scheduler Simulator -- Session 5.4, Scheduling AI Workloads.

Simulates (a deliberately simplified version of) what the Kubernetes
scheduler does: given a list of nodes, each with some available CPU,
memory, and GPU capacity, and a list of Pods, each with resource requests
(some of them requesting GPUs), decide which node -- if any -- each Pod
gets scheduled on.

This is a "first-fit" simulation, not the real scheduler's full
filter-then-score algorithm (no scoring plugins, no affinity/anti-affinity,
no priority/preemption) -- but it enforces the one rule this chapter cares
about getting exactly right: GPUs are requested and consumed as WHOLE,
INDIVISIBLE units. A Pod requesting `gpu: 1` needs a node with at least 1
FULL free GPU -- there is no such thing as satisfying that request by
combining leftover fractions of GPUs across nodes, and no such thing as a
node "sort of" having a GPU free.

No real cluster, no third-party packages -- stdlib only.

Run it:

    python scheduler_sim.py cluster_data.json
"""

import argparse
import json
import sys


# ---------------------------------------------------------------------------
# TODO 1: node_has_capacity
#
# Return True if `node` currently has enough FREE capacity to fit `pod`,
# False otherwise. `node` and `pod` are both dicts with "cpu", "memory_gi",
# and "gpu" keys (numbers). A node "fits" a pod only if ALL THREE of these
# hold:
#   - node["cpu"]       >= pod["cpu"]
#   - node["memory_gi"] >= pod["memory_gi"]
#   - node["gpu"]       >= pod["gpu"]
#
# Note: because gpu counts in this simulation are always whole numbers,
# a plain >= comparison already enforces the "no fractional GPU" rule --
# a pod needing 1 whole GPU can only fit a node that has >= 1 whole GPU
# free RIGHT NOW on its own; there's no mechanism here (or in real
# Kubernetes) to add together leftover slivers of GPU capacity from
# multiple different nodes to satisfy one Pod's request.
# ---------------------------------------------------------------------------
def node_has_capacity(node, pod):
    raise NotImplementedError("TODO 1: implement node_has_capacity")


# ---------------------------------------------------------------------------
# TODO 2: allocate
#
# Mutate `node` IN PLACE to reflect that `pod` has just been scheduled onto
# it: subtract pod["cpu"] from node["cpu"], pod["memory_gi"] from
# node["memory_gi"], and pod["gpu"] from node["gpu"]. Returns nothing.
# ---------------------------------------------------------------------------
def allocate(node, pod):
    raise NotImplementedError("TODO 2: implement allocate")


# ---------------------------------------------------------------------------
# TODO 3: find_node_for_pod
#
# Given `nodes` (a list of node dicts) and a single `pod` dict, return the
# FIRST node in `nodes` (in list order) for which node_has_capacity(node,
# pod) is True. If no node fits, return None.
#
# This is "first-fit" placement -- deliberately simpler than the real
# scheduler's filter-then-score approach, but it's exactly the same FIRST
# STEP: filtering down to nodes that could even take the Pod at all.
# ---------------------------------------------------------------------------
def find_node_for_pod(nodes, pod):
    raise NotImplementedError("TODO 3: implement find_node_for_pod")


# ---------------------------------------------------------------------------
# TODO 4: schedule_pods
#
# Given `nodes` (a list of node dicts) and `pods` (a list of pod dicts, in
# the order they should be considered -- earlier pods get first pick of
# capacity, like a real scheduler processing a queue), decide a placement
# for each pod, in order:
#
#   - Use find_node_for_pod to find an eligible node for the pod.
#   - If one is found: call allocate(node, pod) to deduct its resources
#     from that node (so the NEXT pod sees updated, reduced capacity), and
#     record (pod, node["name"]) as the result for this pod.
#   - If none is found: record (pod, None) -- this pod stays Pending.
#
# Return a list of (pod, node_name_or_None) tuples, one per pod, in the
# same order as the input `pods` list.
#
# IMPORTANT: process pods in the order given, and mutate node capacity as
# you go -- a later pod in the list must see the reduced capacity left
# behind by an earlier pod that was scheduled onto the same node.
# ---------------------------------------------------------------------------
def schedule_pods(nodes, pods):
    raise NotImplementedError("TODO 4: implement schedule_pods")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def load_cluster(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Work on copies so re-running against the same loaded data is safe.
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
    nodes_original = [dict(n) for n in nodes]  # snapshot for the report

    results = schedule_pods(nodes, pods)
    print_report(nodes_original, results)


if __name__ == "__main__":
    sys.exit(main())
