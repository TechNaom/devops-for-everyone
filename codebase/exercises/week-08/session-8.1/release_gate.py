#!/usr/bin/env python3
"""
Release-Readiness Gate Checker -- Session 8.1, CD vs. CI.

Takes a CI pipeline's result (`pipeline_result.json` -- what CI produced:
tests_passed, coverage_pct, security_scan, artifact_version) and a
per-environment release policy (`release_policy.json` -- minimum coverage,
whether manual approval is required, allowed deploy windows) and decides,
for one target environment and one proposed deploy time, whether the
release is ALLOW, BLOCK, or NEEDS_APPROVAL -- with a clear reason.

This is the CD half of the pipeline that CI's pass/fail verdict alone
cannot answer: CI tells you the code is good; this script tells you
whether THIS artifact should actually go to THIS environment right now.

Run it:

    python release_gate.py pipeline_result.json release_policy.json <env> <deploy_time_iso>

Example:

    python release_gate.py pipeline_result.json release_policy.json prod 2026-08-07T21:30:00Z
"""

import json
import sys
from datetime import datetime, timezone

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_deploy_time(iso_string):
    # Accepts "...Z" suffix (UTC) the way the sample data uses it.
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------
# TODO 1: check_quality_gates
#
# `pipeline_result` is the loaded pipeline_result.json dict.
# `env_policy` is the policy dict for ONE environment (e.g. policy["environments"]["prod"]).
#
# Return a list of reason strings -- one per quality gate that FAILED.
# Return an empty list if every quality gate passes.
#
# Checks, in this order:
#   1. pipeline_result["tests_passed"] must be True.
#      If not: "tests did not pass"
#   2. pipeline_result["coverage_pct"] must be >= env_policy["min_coverage"].
#      If not: f"coverage {pct}% is below the required {min}% for this environment"
#   3. If env_policy["block_security_scan_warnings"] is True, then
#      pipeline_result["security_scan"] must be exactly "clean" (not
#      "warnings" and not "failed").
#      If not: f"security scan result '{scan}' is not clean, and this environment blocks that"
#
# Hint: build the list with one `if` per check, appending a reason string
# each time a check fails. Order matters for readable output, not logic.
# ---------------------------------------------------------------------------
def check_quality_gates(pipeline_result, env_policy):
    raise NotImplementedError("TODO 1: implement check_quality_gates")


# ---------------------------------------------------------------------------
# TODO 2: check_deploy_window
#
# `env_policy` is the policy dict for one environment (may have
# `deploy_window` set to None, meaning no restriction at all).
# `deploy_time` is a timezone-aware datetime (already parsed for you).
#
# Return None if the deploy is allowed by the window (or there's no
# window restriction at all). Return a reason STRING if it's blocked.
#
# `deploy_window`, when present, looks like:
#   {"blocked_weekdays": ["Friday", "Saturday", "Sunday"],
#    "blocked_before_hour_utc": 8, "blocked_after_hour_utc": 20}
#
# Checks:
#   - If env_policy["deploy_window"] is None/falsy, return None (no restriction).
#   - If deploy_time's weekday name is in blocked_weekdays, return a reason
#     like: f"deploys are blocked on {weekday_name}"
#   - If deploy_time's UTC hour is >= blocked_after_hour_utc OR
#     < blocked_before_hour_utc, return a reason like:
#     f"deploys outside {before}:00-{after}:00 UTC are blocked (attempted at {hour}:00 UTC)"
#   - Otherwise return None.
#
# Hint: deploy_time.weekday() returns 0 for Monday ... 6 for Sunday --
# WEEKDAY_NAMES[deploy_time.weekday()] gives you the name. deploy_time.hour
# gives you the UTC hour (the sample data is already in UTC).
# ---------------------------------------------------------------------------
def check_deploy_window(env_policy, deploy_time):
    raise NotImplementedError("TODO 2: implement check_deploy_window")


# ---------------------------------------------------------------------------
# TODO 3: decide
#
# Combine the two checks above into one decision. Return a tuple:
#   (decision, reasons)
# where decision is one of the strings "ALLOW", "BLOCK", "NEEDS_APPROVAL",
# and reasons is a list of strings explaining the decision (empty list if
# ALLOW with nothing noteworthy to say).
#
# Logic, in order:
#   1. Run check_quality_gates. If it returns any reasons, decision is
#      "BLOCK" and reasons is exactly what check_quality_gates returned.
#   2. Otherwise, run check_deploy_window. If it returns a reason (not
#      None), decision is "BLOCK" and reasons is [that reason].
#   3. Otherwise, if env_policy["requires_manual_approval"] is True,
#      decision is "NEEDS_APPROVAL" and reasons is
#      ["this environment requires a human approval before release"].
#   4. Otherwise, decision is "ALLOW" and reasons is [].
# ---------------------------------------------------------------------------
def decide(pipeline_result, env_policy, deploy_time):
    raise NotImplementedError("TODO 3: implement decide")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) != 5:
        print("Usage: python release_gate.py <pipeline_result.json> <release_policy.json> <environment> <deploy_time_iso>")
        return 1

    pipeline_result = load_json(sys.argv[1])
    policy = load_json(sys.argv[2])
    env_name = sys.argv[3]
    deploy_time = parse_deploy_time(sys.argv[4])

    if env_name not in policy["environments"]:
        print(f"Unknown environment '{env_name}'. Known environments: {', '.join(policy['environments'])}")
        return 1

    env_policy = policy["environments"][env_name]
    decision, reasons = decide(pipeline_result, env_policy, deploy_time)

    print("Release Readiness Gate")
    print("=======================")
    print(f"Artifact:     {pipeline_result.get('artifact_version', 'unknown')}")
    print(f"Environment:  {env_name}")
    print(f"Deploy time:  {deploy_time.isoformat()} ({WEEKDAY_NAMES[deploy_time.weekday()]})")
    print(f"\nDecision: {decision}")
    if reasons:
        print("Reasons:")
        for reason in reasons:
            print(f"  - {reason}")
    else:
        print("Reasons: all quality gates and deploy-window checks passed.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
