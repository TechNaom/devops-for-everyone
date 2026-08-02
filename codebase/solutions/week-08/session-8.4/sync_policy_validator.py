#!/usr/bin/env python3
"""
ArgoCD Sync-Policy Validator -- Session 8.4, ArgoCD / Flux in Practice --
reference solution.

Takes a list of ArgoCD-style Application summaries (`applications.json`) and
flags risky sync-policy configurations against a small set of policy rules.
See the exercise version's module docstring for the full explanation.

Run it:

    python sync_policy_validator.py applications.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_self_heal_gap(app):
    if app["target_environment"] == "prod" and app["automated_sync"] and not app["self_heal"]:
        return (
            "prod Application has automated sync without selfHeal enabled -- "
            "manual/out-of-band cluster changes won't be reverted to match Git"
        )
    return None


def check_health_check_gap(app):
    if app["automated_sync"] and not app["health_check_configured"]:
        return (
            "automated sync with no health check configured -- ArgoCD can report "
            "Synced even if the deployed workload is actually broken"
        )
    return None


def check_prune_without_sync(app):
    if app["prune"] and not app["automated_sync"]:
        return (
            "prune enabled without automated sync -- deletions will only happen "
            "when a human manually triggers a sync, with no automatic warning first"
        )
    return None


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
