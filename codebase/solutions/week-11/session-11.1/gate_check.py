#!/usr/bin/env python3
"""
CI Gate Classifier -- Session 11.1, DevSecOps Fundamentals -- reference solution.

Takes a pull request's findings.json (a mixed batch of SAST, SCA, and
secret-scanning findings) and policy.json (a curated blocking policy),
classifies every finding as "block" or "advisory", and reports whether
the PR as a whole should be blocked.

Run it:

    python gate_check.py findings.json policy.json
"""

import json
import sys

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def severity_at_least(severity, min_severity):
    return SEVERITY_ORDER[severity] >= SEVERITY_ORDER[min_severity]


def classify_finding(finding, policy):
    # Rule 1: always-block categories (secret scanning) win outright,
    # regardless of severity or whether the finding is net-new.
    if finding["category"] in policy["always_block_categories"]:
        return "block"

    # Rule 2: SCA (dependency) findings -- block only on the exact
    # configured severity AND only if a fix is actually available.
    if finding["tool"] == "trivy":
        if (finding["severity"] == policy["sca_block_severity"]
                and finding["fix_available"] == policy["sca_requires_fix_available"]):
            return "block"
        return "advisory"

    # Rule 3: everything else (SAST-style findings) -- block only if
    # the rule is curated, severity clears the bar, AND it's net-new.
    if (finding["rule_id"] in policy["curated_blocking_rules"]
            and severity_at_least(finding["severity"], policy["min_blocking_severity"])
            and finding["is_net_new"]):
        return "block"

    return "advisory"


def evaluate_gate(findings, policy):
    blocking = []
    advisory = []
    for finding in findings:
        if classify_finding(finding, policy) == "block":
            blocking.append(finding)
        else:
            advisory.append(finding)

    return {
        "blocking": blocking,
        "advisory": advisory,
        "status": "BLOCKED" if blocking else "PASS",
    }


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise skeleton.
# ---------------------------------------------------------------------------

def print_report(pr_name, result):
    print(f"Pull request: {pr_name}")
    print()
    print(f"Blocking findings ({len(result['blocking'])}):")
    print("=" * 60)
    if not result["blocking"]:
        print("  (none)")
    for f in result["blocking"]:
        print(f"  [{f['id']}] {f['tool']:<9} {f['category']:<24} "
              f"severity={f['severity']:<9} net_new={f['is_net_new']!s:<5} "
              f"{f['file']}")

    print()
    print(f"Advisory findings ({len(result['advisory'])}):")
    print("=" * 60)
    if not result["advisory"]:
        print("  (none)")
    for f in result["advisory"]:
        print(f"  [{f['id']}] {f['tool']:<9} {f['category']:<24} "
              f"severity={f['severity']:<9} net_new={f['is_net_new']!s:<5} "
              f"{f['file']}")

    print()
    print("Gate verdict")
    print("=" * 60)
    print(f"Status: {result['status']}")
    if result["status"] == "BLOCKED":
        print(f"({len(result['blocking'])} finding(s) must be resolved before this PR can merge.)")
    else:
        print("(No blocking findings -- advisory items remain visible but do not stop the merge.)")


def main():
    if len(sys.argv) != 3:
        print("Usage: python gate_check.py <findings.json> <policy.json>")
        return 1

    data = load_json(sys.argv[1])
    policy = load_json(sys.argv[2])

    findings = data["findings"]
    result = evaluate_gate(findings, policy)

    print_report(data.get("pull_request", "unknown"), result)

    return 0


if __name__ == "__main__":
    sys.exit(main())
