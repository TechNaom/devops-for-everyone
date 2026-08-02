#!/usr/bin/env python3
"""
Reconciliation Loop Simulator -- Session 8.3, GitOps Principles.

Compares a `desired_state.json` file (the DECLARED state -- what a GitOps
agent reads out of a Git repository: which deployments should exist, which
image version, how many replicas) against a `cluster_state.json` file (the
OBSERVED state -- a snapshot of what's actually running in the cluster
right now) and prints the exact reconciliation ACTIONS a GitOps agent like
ArgoCD or Flux would take to make observed match declared.

This is Session 7.1's drift detector applied to a different layer. 7.1
asked "what changed and how dangerous is it" as a report a human reads
later. This asks "what does the agent DO about it, right now, on its own"
-- CREATE something missing, UPDATE something that drifted, DELETE
something undeclared, or leave alone what already matches (no-op). A real
GitOps agent runs this exact comparison continuously, not once.

Run it:

    python reconcile.py desired_state.json cluster_state.json
"""

import json
import sys

# Fields on a deployment that a reconciliation plan cares about. Anything
# else present in the JSON is ignored for this exercise.
TRACKED_FIELDS = ("image", "replicas")


def load_deployments(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("deployments", {})


# ---------------------------------------------------------------------------
# TODO 1: diff_deployment_names
#
# `desired` and `observed` are dicts keyed by deployment name.
# Return (to_create, to_delete, common) -- three sets of deployment-name
# strings.
#
#   to_create = names in `desired` but NOT in `observed` -- declared in Git,
#               but nothing running in the cluster yet. A GitOps agent
#               would CREATE these.
#   to_delete = names in `observed` but NOT in `desired` -- running in the
#               cluster, but nothing in Git says it should exist. A GitOps
#               agent would DELETE these (this is the pull-based model's
#               whole point: the cluster's state is only ever supposed to
#               reflect Git, nothing else).
#   common    = names present in BOTH -- candidates for an UPDATE if their
#               fields have drifted, or a no-op if they already match.
#
# Hint: set(dict.keys()) gives you a set; sets support - and & directly.
# ---------------------------------------------------------------------------
def diff_deployment_names(desired, observed):
    raise NotImplementedError("TODO 1: implement diff_deployment_names")


# ---------------------------------------------------------------------------
# TODO 2: diff_fields
#
# Both arguments are dicts describing the SAME deployment (by name), one
# from each file -- e.g. {"image": "answer-svc:v2.4.1", "replicas": 4}.
#
# Return a list of (field, desired_value, observed_value) tuples for every
# field in TRACKED_FIELDS whose value differs between the two dicts.
# Return an empty list if every tracked field already matches.
#
# Hint: loop over TRACKED_FIELDS, compare desired_dep.get(field) against
# observed_dep.get(field), and append a tuple whenever they're not equal.
# ---------------------------------------------------------------------------
def diff_fields(desired_dep, observed_dep):
    raise NotImplementedError("TODO 2: implement diff_fields")


# ---------------------------------------------------------------------------
# TODO 3: build_plan
#
# `desired` and `observed` are the full dicts loaded from each file.
# Build and return a list of action dicts, one per deployment that needs
# ANY action, each shaped:
#
#   {"name": <str>, "action": <str>, "reasons": [<str>, ...]}
#
# where `action` is one of "CREATE", "UPDATE", "DELETE". Deployments that
# already match exactly (no tracked field differs) should NOT appear in
# the returned list at all -- they're the no-ops, reported separately by
# the code below (via a count), not listed as an "action".
#
# Logic:
#   1. Call diff_deployment_names to get (to_create, to_delete, common).
#   2. For each name in to_create (sorted): action "CREATE", reasons
#      [f"declared in Git with image={desired[name]['image']!r}, "
#       f"replicas={desired[name]['replicas']} -- not running in cluster"].
#   3. For each name in to_delete (sorted): action "DELETE", reasons
#      [f"running in cluster (image={observed[name]['image']!r}) but not "
#       f"declared anywhere in Git -- undeclared resource"].
#   4. For each name in common (sorted): call diff_fields on the pair. If
#      it returns any differences, action "UPDATE", reasons built as
#      [f"{field}: declared={d!r} but observed={o!r}" for each tuple].
#      If diff_fields returns nothing, skip this name entirely (it's a
#      no-op -- don't add it to the plan).
#
# Hint: build the list in the order CREATE, then DELETE, then UPDATE, so
# the printed report groups actions by kind, matching the sample output.
# ---------------------------------------------------------------------------
def build_plan(desired, observed):
    raise NotImplementedError("TODO 3: implement build_plan")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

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
