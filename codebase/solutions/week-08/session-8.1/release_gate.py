#!/usr/bin/env python3
"""
Release-Readiness Gate Checker -- Session 8.1, CD vs. CI -- reference solution.

Takes a CI pipeline's result (`pipeline_result.json`) and a per-environment
release policy (`release_policy.json`) and decides, for one target
environment and one proposed deploy time, whether the release is ALLOW,
BLOCK, or NEEDS_APPROVAL -- with a clear reason.

Run it:

    python release_gate.py pipeline_result.json release_policy.json <env> <deploy_time_iso>
"""

import json
import sys
from datetime import datetime

WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_deploy_time(iso_string):
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


def check_quality_gates(pipeline_result, env_policy):
    reasons = []

    if not pipeline_result["tests_passed"]:
        reasons.append("tests did not pass")

    coverage = pipeline_result["coverage_pct"]
    min_coverage = env_policy["min_coverage"]
    if coverage < min_coverage:
        reasons.append(f"coverage {coverage}% is below the required {min_coverage}% for this environment")

    if env_policy["block_security_scan_warnings"]:
        scan = pipeline_result["security_scan"]
        if scan != "clean":
            reasons.append(f"security scan result '{scan}' is not clean, and this environment blocks that")

    return reasons


def check_deploy_window(env_policy, deploy_time):
    window = env_policy.get("deploy_window")
    if not window:
        return None

    weekday_name = WEEKDAY_NAMES[deploy_time.weekday()]
    if weekday_name in window.get("blocked_weekdays", []):
        return f"deploys are blocked on {weekday_name}"

    before = window["blocked_before_hour_utc"]
    after = window["blocked_after_hour_utc"]
    hour = deploy_time.hour
    if hour >= after or hour < before:
        return (f"deploys outside {before}:00-{after}:00 UTC are blocked "
                f"(attempted at {hour}:00 UTC)")

    return None


def decide(pipeline_result, env_policy, deploy_time):
    quality_reasons = check_quality_gates(pipeline_result, env_policy)
    if quality_reasons:
        return "BLOCK", quality_reasons

    window_reason = check_deploy_window(env_policy, deploy_time)
    if window_reason:
        return "BLOCK", [window_reason]

    if env_policy["requires_manual_approval"]:
        return "NEEDS_APPROVAL", ["this environment requires a human approval before release"]

    return "ALLOW", []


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
