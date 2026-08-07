#!/usr/bin/env python3
"""
Model Registry Auditor -- Session 12.1, The Model Lifecycle, End to End -- reference solution.

Takes atlas-freight's model_registry.json and deployment_log.json and
flags orphaned deployments, stale champions, and production models with
missing lineage.

Run it:

    python model_registry_audit.py model_registry.json deployment_log.json
"""

import json
import sys
from datetime import date

AS_OF_DATE = date(2026, 8, 5)
MAX_DAYS_SINCE_VALIDATION = 90


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(date_str):
    return date.fromisoformat(date_str)


def find_orphaned_deployments(deployments, registry):
    registry_by_id = {entry["model_id"]: entry for entry in registry}

    orphaned = []
    for deployment in deployments:
        entry = registry_by_id.get(deployment["model_id"])
        if entry is None or entry["stage"] != "production":
            orphaned.append(deployment)
    return orphaned


def find_stale_champions(registry, as_of_date, max_days_since_validation=90):
    stale = []
    for entry in registry:
        if entry["stage"] != "production":
            continue
        if entry["last_validated_date"] is None:
            continue
        days_since = (as_of_date - parse_date(entry["last_validated_date"])).days
        if days_since > max_days_since_validation:
            stale.append(entry)
    return stale


def find_missing_lineage(registry):
    return [
        entry for entry in registry
        if entry["stage"] == "production" and entry["training_run_id"] is None
    ]


def audit_fleet(deployments, registry, as_of_date, max_days_since_validation=90):
    return {
        "orphaned_deployments": find_orphaned_deployments(deployments, registry),
        "stale_champions": find_stale_champions(registry, as_of_date, max_days_since_validation),
        "missing_lineage": find_missing_lineage(registry),
    }


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise skeleton.
# ---------------------------------------------------------------------------

def print_report(company, report, as_of_date, max_days_since_validation):
    print(f"Model registry audit: {company}")
    print(f"As of: {as_of_date.isoformat()}  (staleness policy: {max_days_since_validation} days)")
    print()

    orphaned = report["orphaned_deployments"]
    print(f"Orphaned deployments ({len(orphaned)}):")
    print("=" * 60)
    if not orphaned:
        print("  (none)")
    for d in orphaned:
        print(f"  [{d['deployment_id']}] model_id={d['model_id']:<26} "
              f"env={d['environment']:<11} serving_since={d['serving_since']}")

    print()
    stale = report["stale_champions"]
    print(f"Stale champions ({len(stale)}):")
    print("=" * 60)
    if not stale:
        print("  (none)")
    for m in stale:
        print(f"  [{m['model_id']}] last_validated={m['last_validated_date']} "
              f"promoted={m['promoted_date']}")

    print()
    missing = report["missing_lineage"]
    print(f"Missing lineage ({len(missing)}):")
    print("=" * 60)
    if not missing:
        print("  (none)")
    for m in missing:
        print(f"  [{m['model_id']}] stage={m['stage']:<11} training_run_id=None")

    print()
    total_issues = len(orphaned) + len(stale) + len(missing)
    print("Audit verdict")
    print("=" * 60)
    print(f"Total flagged issues: {total_issues}")
    if total_issues:
        print("(Review each flagged item before trusting what's currently in production.)")
    else:
        print("(No issues found -- registry and deployment log are consistent.)")


def main():
    if len(sys.argv) != 3:
        print("Usage: python model_registry_audit.py <model_registry.json> <deployment_log.json>")
        return 1

    registry_data = load_json(sys.argv[1])
    deployment_data = load_json(sys.argv[2])

    registry = registry_data["registry"]
    deployments = deployment_data["deployments"]

    report = audit_fleet(deployments, registry, AS_OF_DATE, MAX_DAYS_SINCE_VALIDATION)

    company = registry_data.get("company", deployment_data.get("company", "unknown"))
    print_report(company, report, AS_OF_DATE, MAX_DAYS_SINCE_VALIDATION)

    return 0


if __name__ == "__main__":
    sys.exit(main())
