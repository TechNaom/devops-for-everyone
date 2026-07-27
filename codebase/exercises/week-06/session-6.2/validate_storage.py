#!/usr/bin/env python3
"""
validate_storage.py -- flag PVC/Deployment access-mode mismatches.

This is a review tool, not a live-cluster tool: it reads a StorageClass, a
PersistentVolumeClaim, and a Deployment (or StatefulSet) manifest from local
YAML files and checks one specific, common mistake -- a PersistentVolumeClaim
provisioned as ReadWriteOnce (or ReadWriteOncePod) being referenced by a
workload that runs more than one replica across potentially different nodes.

ReadWriteOnce means "mountable read-write by one node at a time." A
Deployment with replicas > 1 has no guarantee all replicas land on the same
node -- in fact the scheduler actively tries to spread them out -- so an RWO
PVC shared across replicas > 1 is a real, reproducible failure: the first
replica's node claims the mount, and every other replica gets stuck in
ContainerCreating.

Usage:
    python validate_storage.py pvc.yaml deployment.yaml
    python validate_storage.py solution/pvc.yaml deployment.yaml
"""

import sys
import yaml

MULTI_NODE_SAFE_MODES = {"ReadOnlyMany", "ReadWriteMany"}
SINGLE_NODE_MODES = {"ReadWriteOnce", "ReadWriteOncePod"}


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_pvc_access_modes(pvc_doc):
    return set(pvc_doc.get("spec", {}).get("accessModes", []))


def get_pvc_claim_names_from_workload(workload_doc):
    """Return the set of PVC claimNames referenced by a Deployment/StatefulSet's Pod template."""
    claim_names = set()
    pod_spec = (
        workload_doc.get("spec", {})
        .get("template", {})
        .get("spec", {})
    )
    for vol in pod_spec.get("volumes", []) or []:
        pvc_ref = vol.get("persistentVolumeClaim")
        if pvc_ref and "claimName" in pvc_ref:
            claim_names.add(pvc_ref["claimName"])
    return claim_names


def get_replica_count(workload_doc):
    return workload_doc.get("spec", {}).get("replicas", 1)


def validate(pvc_path, workload_path):
    pvc_doc = load_yaml(pvc_path)
    workload_doc = load_yaml(workload_path)

    pvc_name = pvc_doc.get("metadata", {}).get("name", "<unnamed>")
    access_modes = get_pvc_access_modes(pvc_doc)
    replicas = get_replica_count(workload_doc)
    referenced_claims = get_pvc_claim_names_from_workload(workload_doc)

    issues = []

    if pvc_name not in referenced_claims:
        print(f"Note: workload manifest does not reference PVC '{pvc_name}' by name; "
              f"it references: {sorted(referenced_claims) or 'none'}. Nothing to cross-check.")
        return issues

    single_node_only = access_modes & SINGLE_NODE_MODES
    multi_node_safe = access_modes & MULTI_NODE_SAFE_MODES

    if single_node_only and not multi_node_safe and replicas > 1:
        issues.append(
            f"MISMATCH: PVC '{pvc_name}' has accessModes={sorted(access_modes)} "
            f"(single-node only), but the workload requests replicas={replicas}. "
            f"A ReadWriteOnce-family volume can only be mounted read-write by one "
            f"node at a time -- replica #1 will bind it, and every other replica "
            f"scheduled onto a different node will get stuck in ContainerCreating. "
            f"Fix: change accessModes to ReadOnlyMany (if replicas only read the "
            f"volume) or ReadWriteMany (if multiple replicas must also write)."
        )

    if not issues:
        print(f"OK: PVC '{pvc_name}' (accessModes={sorted(access_modes)}) is compatible "
              f"with workload replicas={replicas}.")
    else:
        for issue in issues:
            print(issue)

    return issues


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: python {sys.argv[0]} <pvc.yaml> <deployment.yaml>")
        sys.exit(2)

    found_issues = validate(sys.argv[1], sys.argv[2])
    sys.exit(1 if found_issues else 0)
