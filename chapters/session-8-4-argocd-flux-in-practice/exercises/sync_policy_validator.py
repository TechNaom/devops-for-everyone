#!/usr/bin/env python3
"""
ArgoCD Sync-Policy Validator -- Session 8.4, ArgoCD / Flux in Practice.

Takes a list of ArgoCD-style Application summaries (`applications.json` --
each with target_environment, automated_sync, self_heal, prune, and
health_check_configured) and flags risky sync-policy configurations against
a small set of policy rules:

  1. A prod Application running automated sync without selfHeal -- drift
     (manual or out-of-band changes) will sit in the cluster indefinitely
     instead of being reverted back to match Git.
  2. An Application running automated sync with no custom health check
     configured -- ArgoCD can report "Synced" while the actual workload is
     silently broken, because sync status and health status are different
     signals (Session 8.4, Part 3).
  3. An Application with prune enabled but automated sync disabled -- prune
     only takes effect on a sync, so deletions only happen the moment a
     human manually triggers one, with no automatic warning beforehand.

This is the GitOps equivalent of Session 8.1's release-readiness gate: CI's
verdict and CD's release decision were two different questions there; here,
"the sync policy is technically valid YAML" and "this sync policy is safe to
run in this environment" are two different questions too.

Run it:

    python sync_policy_validator.py applications.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: check_self_heal_gap
#
# `app` is one Application dict from applications.json.
#
# Return a reason STRING if this is a risky configuration, or None if it's
# fine.
#
# Rule: if app["target_environment"] == "prod" AND app["automated_sync"] is
# True AND app["self_heal"] is False, that's risky -- return a reason like:
#   "prod Application has automated sync without selfHeal enabled -- "
#   "manual/out-of-band cluster changes won't be reverted to match Git"
#
# Otherwise return None.
# ---------------------------------------------------------------------------
def check_self_heal_gap(app):
    raise NotImplementedError("TODO 1: implement check_self_heal_gap")


# ---------------------------------------------------------------------------
# TODO 2: check_health_check_gap
#
# `app` is one Application dict from applications.json.
#
# Return a reason STRING if this is a risky configuration, or None if it's
# fine.
#
# Rule: if app["automated_sync"] is True AND app["health_check_configured"]
# is False, that's risky -- return a reason like:
#   "automated sync with no health check configured -- ArgoCD can report "
#   "Synced even if the deployed workload is actually broken"
#
# Otherwise return None.
# ---------------------------------------------------------------------------
def check_health_check_gap(app):
    raise NotImplementedError("TODO 2: implement check_health_check_gap")


# ---------------------------------------------------------------------------
# TODO 3: check_prune_without_sync
#
# `app` is one Application dict from applications.json.
#
# Return a reason STRING if this is a risky configuration, or None if it's
# fine.
#
# Rule: if app["prune"] is True AND app["automated_sync"] is False, that's
# risky -- return a reason like:
#   "prune enabled without automated sync -- deletions will only happen "
#   "when a human manually triggers a sync, with no automatic warning first"
#
# Otherwise return None.
# ---------------------------------------------------------------------------
def check_prune_without_sync(app):
    raise NotImplementedError("TODO 3: implement check_prune_without_sync")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def evaluate_application(app):
    """Run all three checks and combine into a (risk_level, reasons) result."""
    reasons = []

    self_heal_reason = check_self_heal_gap(app)
    if self_heal_reason:
        reasons.append(self_heal_reason)

    health_reason = check_health_check_gap(app)
    if health_reason:
        reasons.append(health_reason)

    prune_reason = check_prune_without_sync(app)
    if prune_reason:
        reasons.append(prune_reason)

    if self_heal_reason or health_reason:
        risk_level = "HIGH_RISK"
    elif prune_reason:
        risk_level = "WARN"
    else:
        risk_level = "OK"

    return risk_level, reasons


def main():
    if len(sys.argv) != 2:
        print("Usage: python sync_policy_validator.py <applications.json>")
        return 1

    applications = load_json(sys.argv[1])

    print("ArgoCD Sync-Policy Validator")
    print("=============================")

    counts = {"OK": 0, "WARN": 0, "HIGH_RISK": 0}

    for app in applications:
        risk_level, reasons = evaluate_application(app)
        counts[risk_level] += 1

        print(f"\n{app['name']}  [{app['target_environment']}]  ->  {risk_level}")
        print(
            f"  automated_sync={app['automated_sync']}  self_heal={app['self_heal']}  "
            f"prune={app['prune']}  health_check_configured={app['health_check_configured']}"
        )
        if reasons:
            for reason in reasons:
                print(f"  - {reason}")
        else:
            print("  - no risky configuration flagged")

    print("\nSummary")
    print("-------")
    print(f"OK: {counts['OK']}   WARN: {counts['WARN']}   HIGH_RISK: {counts['HIGH_RISK']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
