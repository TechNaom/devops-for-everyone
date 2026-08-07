#!/usr/bin/env python3
"""
Model Registry Auditor -- Session 12.1, The Model Lifecycle, End to End.

Takes atlas-freight's `model_registry.json` -- the system of record for
every model that has ever been promoted past the experiment stage -- and
`deployment_log.json` -- what's actually serving traffic right now -- and
answers the question atlas-freight's eta-predictor incident proved nobody
could answer under pressure: "is what's running actually what the
registry says is running, and is it still trustworthy?"

Three specific failure modes to flag, each one a real thing that went
wrong in the eta-predictor incident this chapter's lesson walks through:

  - ORPHANED DEPLOYMENTS: a deployment log entry whose model_id either
    has no matching registry entry at all, or whose registry entry
    exists but isn't in the "production" stage. Both mean the same
    thing operationally: something is serving traffic that the registry
    doesn't recognize as a legitimate production model.

  - STALE CHAMPIONS: a production-stage model whose last_validated_date
    is more than `max_days_since_validation` (default 90) days before
    the audit's as-of date. eta-predictor served traffic for 214 days
    with no re-validation before its incident -- this is the check that
    would have caught it well before the incident happened.

  - MISSING LINEAGE: a production-stage model with training_run_id set
    to null. A production model with no linked training run cannot be
    reproduced or audited -- nobody can say with certainty what data it
    was trained on.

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
    """Parse an ISO date string ('YYYY-MM-DD') into a datetime.date."""
    return date.fromisoformat(date_str)


# ---------------------------------------------------------------------------
# TODO 1: find_orphaned_deployments
#
# `deployments` is the list of dicts from deployment_log.json, e.g.:
#   {"deployment_id": "dep-001", "model_id": "eta-predictor",
#    "environment": "production", "serving_since": "2026-01-06"}
#
# `registry` is the list of dicts from model_registry.json, e.g.:
#   {"model_id": "eta-predictor", "name": "ETA Predictor",
#    "stage": "production", "training_run_id": "run-2026-01-05-eta-v4",
#    "promoted_date": "2026-01-05", "last_validated_date": "2026-01-05"}
#
# A deployment is ORPHANED if either of these is true:
#   (a) its model_id has NO matching entry in `registry` at all, OR
#   (b) its model_id DOES have a matching registry entry, but that
#       entry's "stage" is anything other than "production"
#       (e.g. a deployment log entry for a model the registry says is
#       "deprecated" or "retired" -- something is still serving traffic
#       the registry no longer considers a legitimate production model)
#
# Return a list of the offending deployment dicts (from `deployments`),
# unchanged, in their original order.
#
# Hint: build a lookup dict of registry entries keyed by model_id first
# -- you'll need it for TODO 2 and TODO 3 as well.
# ---------------------------------------------------------------------------
def find_orphaned_deployments(deployments, registry):
    raise NotImplementedError("TODO 1: implement find_orphaned_deployments")


# ---------------------------------------------------------------------------
# TODO 2: find_stale_champions
#
# `registry` is the list of dicts from model_registry.json (see above).
# `as_of_date` is a datetime.date to measure staleness against.
# `max_days_since_validation` is the policy threshold (default 90).
#
# A registry entry is a STALE CHAMPION if ALL of these are true:
#   - its "stage" is "production"
#   - its "last_validated_date" is not null
#   - the number of days between last_validated_date and as_of_date is
#     STRICTLY GREATER THAN max_days_since_validation
#
# (A production model with last_validated_date == null is a MISSING
#  LINEAGE or otherwise broken case, not a "stale" one -- TODO 3 and the
#  report below handle that separately. Don't flag it here.)
#
# Return a list of the offending registry dicts, unchanged, in their
# original order.
#
# Hint: (as_of_date - parse_date(entry["last_validated_date"])).days
# gives you the day count directly.
# ---------------------------------------------------------------------------
def find_stale_champions(registry, as_of_date, max_days_since_validation=90):
    raise NotImplementedError("TODO 2: implement find_stale_champions")


# ---------------------------------------------------------------------------
# TODO 3: find_missing_lineage
#
# `registry` is the list of dicts from model_registry.json.
#
# A registry entry has MISSING LINEAGE if BOTH of these are true:
#   - its "stage" is "production"
#   - its "training_run_id" is null
#
# Return a list of the offending registry dicts, unchanged, in their
# original order.
# ---------------------------------------------------------------------------
def find_missing_lineage(registry):
    raise NotImplementedError("TODO 3: implement find_missing_lineage")


# ---------------------------------------------------------------------------
# TODO 4: audit_fleet
#
# Combine the three checks above into one report. `deployments` and
# `registry` are the lists loaded from the two JSON files;
# `as_of_date` and `max_days_since_validation` are passed straight
# through to find_stale_champions.
#
# Return a dict:
#   {
#     "orphaned_deployments": find_orphaned_deployments(deployments, registry),
#     "stale_champions": find_stale_champions(registry, as_of_date, max_days_since_validation),
#     "missing_lineage": find_missing_lineage(registry),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself, just call them and
# assemble the results.
# ---------------------------------------------------------------------------
def audit_fleet(deployments, registry, as_of_date, max_days_since_validation=90):
    raise NotImplementedError("TODO 4: implement audit_fleet")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
