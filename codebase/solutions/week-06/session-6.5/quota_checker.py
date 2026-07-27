#!/usr/bin/env python3
"""
Quota Gatekeeper -- Session 6.5, Multi-Tenancy on Shared GPU Clusters.
REFERENCE SOLUTION.

Simulates the two admission-time checks a real cluster applies to every Pod
in a quota'd namespace, in the order a real cluster applies them:

  1. LimitRange max -- does this ONE pod, by itself, ask for more of any
     resource than the namespace's LimitRange allows a single container to
     request? This is a per-pod ceiling, checked independently of anything
     else running in the namespace.
  2. ResourceQuota hard -- if the LimitRange check passes, would ADMITTING
     this pod push the namespace's cumulative usage (already-used + this
     pod's request) past its ResourceQuota hard limit, for any resource
     (cpu, memory, GPU count, or pod count)? This is a namespace-wide
     budget, checked cumulatively across every pod admitted so far.

A pod that fails either check is rejected -- exactly as `kubectl apply`
against a real cluster would reject it via the LimitRange and ResourceQuota
admission controllers, with no partial credit for "it was close."

No live cluster, no third-party packages beyond PyYAML (used only to
parse the manifests) -- everything else is stdlib.

Run it:

    python quota_checker.py quota_manifests.yaml pending_pods.json
"""

import json
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    print("This script needs PyYAML. Install it with: pip install pyyaml")
    sys.exit(2)


# ---------------------------------------------------------------------------
# TODO 1 (SOLVED): parse_quantity
# ---------------------------------------------------------------------------
def parse_quantity(value):
    """Parse a Kubernetes-style quantity string into a plain float.

    Handles the two shapes this exercise's manifests actually use:
    a bare number ("16", "4", "10") and a Gi-suffixed memory value ("64Gi").
    Real Kubernetes quantities support far more suffixes (Mi, m, etc.) --
    this exercise deliberately only needs Gi and bare numbers.
    """
    if isinstance(value, (int, float)):
        return float(value)
    value = str(value).strip()
    if value.endswith("Gi"):
        return float(value[:-2])
    return float(value)


# ---------------------------------------------------------------------------
# Everything in this loading section is done for you -- it turns the raw
# YAML documents into a simple per-namespace dict this script's admission
# logic can work with directly:
#
#   namespaces = {
#     "research": {
#       "quota_hard":  {"cpu": 16.0, "memory_gi": 64.0, "gpu": 4.0, "pods": 10.0},
#       "quota_used":  {"cpu": 10.0, "memory_gi": 40.0, "gpu": 3.0, "pods": 6.0},
#       "limit_max":   {"cpu": 8.0,  "memory_gi": 32.0, "gpu": 2.0},
#     },
#     ...
#   }
# ---------------------------------------------------------------------------
_QUOTA_KEY_MAP = {
    "requests.cpu": "cpu",
    "requests.memory": "memory_gi",
    "requests.nvidia.com/gpu": "gpu",
    "pods": "pods",
}
_LIMIT_KEY_MAP = {
    "cpu": "cpu",
    "memory": "memory_gi",
    "nvidia.com/gpu": "gpu",
}


def load_namespaces(path):
    with open(path, "r", encoding="utf-8") as f:
        docs = [d for d in yaml.safe_load_all(f) if d]

    namespaces = {}

    def ns_entry(name):
        return namespaces.setdefault(
            name, {"quota_hard": {}, "quota_used": {}, "limit_max": {}}
        )

    for doc in docs:
        kind = doc.get("kind")
        ns_name = doc.get("metadata", {}).get("namespace")
        if ns_name is None:
            continue
        entry = ns_entry(ns_name)

        if kind == "ResourceQuota":
            hard = doc.get("spec", {}).get("hard", {}) or {}
            used = doc.get("status", {}).get("used", {}) or {}
            for raw_key, our_key in _QUOTA_KEY_MAP.items():
                if raw_key in hard:
                    entry["quota_hard"][our_key] = parse_quantity(hard[raw_key])
                if raw_key in used:
                    entry["quota_used"][our_key] = parse_quantity(used[raw_key])

        elif kind == "LimitRange":
            for limit_entry in doc.get("spec", {}).get("limits", []) or []:
                if limit_entry.get("type") != "Container":
                    continue
                max_block = limit_entry.get("max", {}) or {}
                for raw_key, our_key in _LIMIT_KEY_MAP.items():
                    if raw_key in max_block:
                        entry["limit_max"][our_key] = parse_quantity(max_block[raw_key])

    # Fill in zero defaults for anything a namespace's manifests didn't set,
    # so the admission logic never has to special-case a missing key.
    for entry in namespaces.values():
        for key in ("cpu", "memory_gi", "gpu", "pods"):
            entry["quota_hard"].setdefault(key, float("inf"))
            entry["quota_used"].setdefault(key, 0.0)

    return namespaces


def load_pending_pods(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 2 (SOLVED): check_limit_range
#
# Return (ok, violations) for whether `pod`, BY ITSELF, fits within
# `limit_max` (the namespace's LimitRange max per container). Only cpu,
# memory_gi, and gpu are checked (pod count has no meaning for a single
# pod's own resource shape). A resource with no `limit_max` entry (meaning
# the LimitRange didn't cap it) is treated as unbounded -- nothing to
# violate.
# ---------------------------------------------------------------------------
def check_limit_range(pod, limit_max):
    violations = []
    for key, label in (("cpu", "cpu"), ("memory_gi", "memory"), ("gpu", "nvidia.com/gpu")):
        cap = limit_max.get(key)
        if cap is None:
            continue
        requested = pod.get(key, 0)
        if requested > cap:
            violations.append(
                f"requests {label}={requested} but namespace LimitRange max "
                f"{label}={cap} (per-pod ceiling, independent of quota)"
            )
    return (len(violations) == 0, violations)


# ---------------------------------------------------------------------------
# TODO 3 (SOLVED): check_resource_quota
#
# Return (ok, violations) for whether ADMITTING `pod` would push
# `quota_used` past `quota_hard`, for cpu, memory_gi, gpu, and pods (+1 pod
# always). This checks the CUMULATIVE namespace budget, not the pod alone.
# ---------------------------------------------------------------------------
def check_resource_quota(pod, quota_used, quota_hard):
    violations = []
    for key, label in (
        ("cpu", "cpu"),
        ("memory_gi", "memory"),
        ("gpu", "nvidia.com/gpu"),
    ):
        projected = quota_used[key] + pod.get(key, 0)
        if projected > quota_hard[key]:
            violations.append(
                f"would push requests.{label} to {projected} but "
                f"ResourceQuota hard cap is {quota_hard[key]} "
                f"(already using {quota_used[key]})"
            )
    projected_pods = quota_used["pods"] + 1
    if projected_pods > quota_hard["pods"]:
        violations.append(
            f"would push pod count to {int(projected_pods)} but "
            f"ResourceQuota hard cap is {int(quota_hard['pods'])} "
            f"(already using {int(quota_used['pods'])})"
        )
    return (len(violations) == 0, violations)


# ---------------------------------------------------------------------------
# TODO 4 (SOLVED): admit_pending_pods
#
# Process `pods` IN ORDER against `namespaces`. For each pod:
#   - Look up its namespace's entry. If the namespace isn't known at all,
#     record it as REJECTED with that as the reason.
#   - Run check_limit_range first. If it fails, reject -- do NOT check
#     quota (a real cluster's LimitRange admission controller runs first
#     and rejects immediately; ResourceQuota never even gets consulted).
#   - If LimitRange passes, run check_resource_quota. If it fails, reject.
#   - If both pass, ADMIT the pod, and mutate that namespace's quota_used
#     in place (add cpu/memory_gi/gpu, +1 pod) so the NEXT pod in the list
#     sees the updated, reduced headroom -- exactly like the Core exercise
#     from Session 5.4 mutated node capacity as it scheduled each pod.
#
# Return a list of dicts, one per pod, each with at least:
#   {"pod": <pod dict>, "admitted": bool, "reasons": [str, ...]}
# ---------------------------------------------------------------------------
def admit_pending_pods(namespaces, pods):
    results = []
    for pod in pods:
        ns_name = pod["namespace"]
        entry = namespaces.get(ns_name)
        if entry is None:
            results.append({
                "pod": pod,
                "admitted": False,
                "reasons": [f"namespace '{ns_name}' has no quota/limit manifests loaded"],
            })
            continue

        lr_ok, lr_violations = check_limit_range(pod, entry["limit_max"])
        if not lr_ok:
            results.append({"pod": pod, "admitted": False, "reasons": lr_violations})
            continue

        quota_ok, quota_violations = check_resource_quota(
            pod, entry["quota_used"], entry["quota_hard"]
        )
        if not quota_ok:
            results.append({"pod": pod, "admitted": False, "reasons": quota_violations})
            continue

        entry["quota_used"]["cpu"] += pod.get("cpu", 0)
        entry["quota_used"]["memory_gi"] += pod.get("memory_gi", 0)
        entry["quota_used"]["gpu"] += pod.get("gpu", 0)
        entry["quota_used"]["pods"] += 1
        results.append({"pod": pod, "admitted": True, "reasons": []})

    return results


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(namespaces_original, results, namespaces_final):
    print("Quota Gatekeeper -- admission report")
    print("=" * 60)
    admitted = sum(1 for r in results if r["admitted"])
    rejected = len(results) - admitted
    for r in results:
        pod = r["pod"]
        tag = "ADMITTED" if r["admitted"] else "REJECTED"
        gpu_note = f", gpu={pod['gpu']}" if pod.get("gpu") else ""
        print(f"  [{tag:8}] {pod['namespace']:<17} {pod['name']:<18} "
              f"(cpu={pod['cpu']}, mem={pod['memory_gi']}Gi{gpu_note})")
        for reason in r["reasons"]:
            print(f"             -> {reason}")
    print("-" * 60)
    print(f"  Total: {len(results)}  |  Admitted: {admitted}  |  Rejected: {rejected}")

    print("\nFinal quota usage per namespace:")
    for ns_name, entry in namespaces_final.items():
        used = entry["quota_used"]
        hard = entry["quota_hard"]
        print(f"  {ns_name}:")
        print(f"    cpu:       {used['cpu']}/{hard['cpu']}")
        print(f"    memory_gi: {used['memory_gi']}/{hard['memory_gi']}")
        print(f"    gpu:       {used['gpu']}/{hard['gpu']}")
        print(f"    pods:      {int(used['pods'])}/{int(hard['pods'])}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python quota_checker.py <quota_manifests.yaml> <pending_pods.json>")
        return 2

    namespaces = load_namespaces(sys.argv[1])
    pods = load_pending_pods(sys.argv[2])

    # Snapshot starting usage for the report, since admit_pending_pods
    # mutates `namespaces` in place as it goes.
    namespaces_original = {
        ns: {k: dict(v) for k, v in entry.items()} for ns, entry in namespaces.items()
    }

    results = admit_pending_pods(namespaces, pods)
    print_report(namespaces_original, results, namespaces)
    return 0


if __name__ == "__main__":
    sys.exit(main())
