#!/usr/bin/env python3
"""
Reconciliation Loop Simulator -- Session 8.3, GitOps Principles -- reference solution.

Compares a `desired_state.json` file (the DECLARED state -- what a GitOps
agent reads out of a Git repository) against a `cluster_state.json` file
(the OBSERVED state -- what's actually running in the cluster right now)
and prints the exact reconciliation actions a GitOps agent like ArgoCD or
Flux would take: CREATE, UPDATE, DELETE, or no-op, per deployment.

Run it:

    python reconcile.py desired_state.json cluster_state.json
"""

import json
import sys

TRACKED_FIELDS = ("image", "replicas")


def load_deployments(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("deployments", {})


def diff_deployment_names(desired, observed):
    desired_names = set(desired.keys())
    observed_names = set(observed.keys())
    to_create = desired_names - observed_names
    to_delete = observed_names - desired_names
    common = desired_names & observed_names
    return to_create, to_delete, common


def diff_fields(desired_dep, observed_dep):
    changes = []
    for field in TRACKED_FIELDS:
        d_val = desired_dep.get(field)
        o_val = observed_dep.get(field)
        if d_val != o_val:
            changes.append((field, d_val, o_val))
    return changes


def build_plan(desired, observed):
    to_create, to_delete, common = diff_deployment_names(desired, observed)
    plan = []

    for name in sorted(to_create):
        dep = desired[name]
        plan.append({
            "name": name,
            "action": "CREATE",
            "reasons": [
                f"declared in Git with image={dep['image']!r}, "
                f"replicas={dep['replicas']} -- not running in cluster"
            ],
        })

    for name in sorted(to_delete):
        dep = observed[name]
        plan.append({
            "name": name,
            "action": "DELETE",
            "reasons": [
                f"running in cluster (image={dep['image']!r}) but not "
                f"declared anywhere in Git -- undeclared resource"
            ],
        })

    for name in sorted(common):
        changes = diff_fields(desired[name], observed[name])
        if not changes:
            continue
        plan.append({
            "name": name,
            "action": "UPDATE",
            "reasons": [f"{field}: declared={d!r} but observed={o!r}" for field, d, o in changes],
        })

    return plan


def count_noops(desired, observed):
    _, _, common = diff_deployment_names(desired, observed)
    noop = 0
    for name in common:
        if not diff_fields(desired[name], observed[name]):
            noop += 1
    return noop


def print_report(plan, noop_count):
    print("GitOps Reconciliation Plan")
    print("=" * 27)

    creates = [a for a in plan if a["action"] == "CREATE"]
    deletes = [a for a in plan if a["action"] == "DELETE"]
    updates = [a for a in plan if a["action"] == "UPDATE"]

    if creates:
        print(f"\n+ CREATE ({len(creates)})")
        for a in creates:
            print(f"  {a['name']}")
            for reason in a["reasons"]:
                print(f"      {reason}")

    if deletes:
        print(f"\n- DELETE ({len(deletes)})")
        for a in deletes:
            print(f"  {a['name']}")
            for reason in a["reasons"]:
                print(f"      {reason}")

    if updates:
        print(f"\n~ UPDATE ({len(updates)})")
        for a in updates:
            print(f"  {a['name']}")
            for reason in a["reasons"]:
                print(f"      {reason}")

    print(f"\n(no-op -- already reconciled: {noop_count} deployment(s))")

    print("-" * 27)
    print(f"Total actions: {len(plan)}  |  CREATE: {len(creates)}  |  "
          f"DELETE: {len(deletes)}  |  UPDATE: {len(updates)}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python reconcile.py <desired_state.json> <cluster_state.json>")
        return 1

    desired = load_deployments(sys.argv[1])
    observed = load_deployments(sys.argv[2])

    plan = build_plan(desired, observed)
    noop_count = count_noops(desired, observed)
    print_report(plan, noop_count)
    return 0


if __name__ == "__main__":
    sys.exit(main())
