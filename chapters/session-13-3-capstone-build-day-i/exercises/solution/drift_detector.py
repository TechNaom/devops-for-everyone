#!/usr/bin/env python3
"""
Deployment Drift Detector -- Session 13.3, Capstone Build Day I. Reference solution.

Takes `declared_manifests.json` -- corvus-desk's GitOps source of truth
-- and `live_pods.json` -- what's actually running in the cluster right
now -- and flags the same three things this chapter's Sub-topic 4
failure was built entirely around: pods whose config has drifted from
what's declared, pods running with no matching declaration at all, and
declared deployments with no live pod actually serving traffic.

Three INDEPENDENT checks:

  - DRIFTED PODS: a live pod whose deployment_name matches a declared
    entry, but whose image or env dict doesn't match exactly. This is
    the "someone hand-patched a live pod and never wrote it back to
    Git" case from this chapter's own worked failure.

  - ORPHANED LIVE PODS: a live pod whose deployment_name has NO matching
    entry in the declared manifests at all -- something is running that
    the GitOps source of truth doesn't know about.

  - UNDEPLOYED DECLARATIONS: a declared deployment with NO matching live
    pod -- something Git says should be running, but isn't.

Run it:

    python drift_detector.py declared_manifests.json live_pods.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: find_drifted_pods
#
# `live_pods` is the list of dicts from live_pods.json, e.g.:
#   {"pod_name": "corvus-retrieval-svc-7f9c-abc12",
#    "deployment_name": "corvus-retrieval-svc",
#    "image": "corvus-desk/retrieval:1.4.0",
#    "env": {"LOG_LEVEL": "info", "MAX_CONTEXT_TOKENS": "4096"}}
#
# `declared` is the list of dicts from declared_manifests.json, e.g.:
#   {"deployment_name": "corvus-retrieval-svc",
#    "image": "corvus-desk/retrieval:1.4.0",
#    "env": {"LOG_LEVEL": "info", "MAX_CONTEXT_TOKENS": "4096"}}
#
# A live pod is DRIFTED if BOTH of these are true:
#   (a) its deployment_name DOES have a matching entry in `declared`
#   (b) either its "image" doesn't exactly equal the declared entry's
#       "image", OR its "env" dict doesn't exactly equal the declared
#       entry's "env" dict
#
# (A live pod with NO matching declared entry at all is a different,
#  separate problem -- TODO 2 -- don't flag it here.)
#
# Return a list of dicts: {"pod_name": ..., "deployment_name": ...,
# "reason": "image" or "env" or "image,env"} for every drifted pod, in
# original live_pods order.
#
# Hint: build a lookup dict of declared entries keyed by
# deployment_name first -- you'll need it for TODO 2 and TODO 3 as well.
# ---------------------------------------------------------------------------
def find_drifted_pods(live_pods, declared):
    declared_by_name = {d["deployment_name"]: d for d in declared}
    results = []
    for pod in live_pods:
        entry = declared_by_name.get(pod["deployment_name"])
        if entry is None:
            continue
        reasons = []
        if pod["image"] != entry["image"]:
            reasons.append("image")
        if pod["env"] != entry["env"]:
            reasons.append("env")
        if reasons:
            results.append({
                "pod_name": pod["pod_name"],
                "deployment_name": pod["deployment_name"],
                "reason": ",".join(reasons),
            })
    return results


# ---------------------------------------------------------------------------
# TODO 2: find_orphaned_live_pods
#
# `live_pods` and `declared` are as above.
#
# A live pod is ORPHANED if its deployment_name has NO matching entry in
# `declared` at all.
#
# Return a list of the offending live pod dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_orphaned_live_pods(live_pods, declared):
    declared_names = {d["deployment_name"] for d in declared}
    return [pod for pod in live_pods if pod["deployment_name"] not in declared_names]


# ---------------------------------------------------------------------------
# TODO 3: find_undeployed_declarations
#
# `live_pods` and `declared` are as above.
#
# A declared entry is UNDEPLOYED if its deployment_name has NO matching
# live pod at all (i.e. no pod in `live_pods` has that deployment_name).
#
# Return a list of the offending declared dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_undeployed_declarations(live_pods, declared):
    live_names = {pod["deployment_name"] for pod in live_pods}
    return [d for d in declared if d["deployment_name"] not in live_names]


# ---------------------------------------------------------------------------
# TODO 4: audit_drift
#
# Combine the three checks above into one report dict:
#   {
#     "drifted_pods": find_drifted_pods(live_pods, declared),
#     "orphaned_live_pods": find_orphaned_live_pods(live_pods, declared),
#     "undeployed_declarations": find_undeployed_declarations(live_pods, declared),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself.
# ---------------------------------------------------------------------------
def audit_drift(live_pods, declared):
    return {
        "drifted_pods": find_drifted_pods(live_pods, declared),
        "orphaned_live_pods": find_orphaned_live_pods(live_pods, declared),
        "undeployed_declarations": find_undeployed_declarations(live_pods, declared),
    }


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(cluster, report):
    print(f"Deployment drift audit: {cluster}")
    print()

    drifted = report["drifted_pods"]
    print(f"Drifted pods ({len(drifted)}):")
    print("=" * 60)
    if not drifted:
        print("  (none)")
    for d in drifted:
        print(f"  [{d['pod_name']}] deployment={d['deployment_name']:<22} drift={d['reason']}")

    print()
    orphaned = report["orphaned_live_pods"]
    print(f"Orphaned live pods ({len(orphaned)}):")
    print("=" * 60)
    if not orphaned:
        print("  (none)")
    for o in orphaned:
        print(f"  [{o['pod_name']}] deployment={o['deployment_name']} -- no matching declaration")

    print()
    undeployed = report["undeployed_declarations"]
    print(f"Undeployed declarations ({len(undeployed)}):")
    print("=" * 60)
    if not undeployed:
        print("  (none)")
    for u in undeployed:
        print(f"  [{u['deployment_name']}] declared but no live pod is running")

    print()
    total_issues = len(drifted) + len(orphaned) + len(undeployed)
    print("Audit verdict")
    print("=" * 60)
    print(f"Total flagged issues: {total_issues}")
    if total_issues:
        print("(This cluster would fail the 'reproducible from a clean state' check.)")
    else:
        print("(Live cluster state matches the GitOps source of truth exactly.)")


def main():
    if len(sys.argv) != 3:
        print("Usage: python drift_detector.py <declared_manifests.json> <live_pods.json>")
        return 1

    declared_data = load_json(sys.argv[1])
    live_data = load_json(sys.argv[2])

    declared = declared_data["declared"]
    live_pods = live_data["live_pods"]

    report = audit_drift(live_pods, declared)

    cluster = live_data.get("cluster", "unknown")
    print_report(cluster, report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
