#!/usr/bin/env python3
"""
CI Gate Classifier -- Session 11.1, DevSecOps Fundamentals.

Takes a single pull request's `findings.json` -- a mixed batch of SAST
(Semgrep), SCA (Trivy), and secret-scanning (Gitleaks) findings -- plus
`policy.json` -- a curated blocking policy -- and answers the question
this chapter's whole point turns on: NOT "does this PR have security
findings" (almost every PR does, once you turn scanners on), but
"which of these findings actually deserve to block the merge, and
which should just be visible, non-blocking, advisory noise?"

The policy encodes exactly the shape this chapter argues for:

  - ANY hardcoded-secret finding blocks, always -- regardless of
    severity, and regardless of whether it's in code this PR actually
    touched (is_net_new) or was already sitting in the repo. A live
    credential is exploitable the instant it exists, independent of
    when it was committed.

  - SAST findings (Semgrep) block ONLY if: the rule is in the curated
    high-confidence list, the severity meets the policy's minimum, AND
    the finding is net-new (part of this PR's actual diff). A SAST
    finding on code this PR didn't touch, or from a rule outside the
    curated set, or below the severity bar, is advisory only.

  - SCA findings (Trivy) block ONLY if severity is critical AND a fix
    is actually available. A critical CVE with no upgrade path yet
    would just stall the PR indefinitely if it blocked -- it's
    advisory (tracked, visible, escalation-worthy) until a fix exists.

  - Everything else is advisory: visible in the report, doesn't block.

Run it:

    python gate_check.py findings.json policy.json
"""

import json
import sys

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: severity_at_least
#
# Return True if `severity` is at or above `min_severity`, using
# SEVERITY_ORDER above (low=0, medium=1, high=2, critical=3).
#
# Examples: severity_at_least("high", "high") -> True
#           severity_at_least("critical", "high") -> True
#           severity_at_least("medium", "high") -> False
# ---------------------------------------------------------------------------
def severity_at_least(severity, min_severity):
    raise NotImplementedError("TODO 1: implement severity_at_least")


# ---------------------------------------------------------------------------
# TODO 2: classify_finding
#
# `finding` is one dict from findings.json, e.g.:
#   {"id": "F2", "tool": "semgrep", "category": "sql-injection",
#    "rule_id": "sql-injection-fstring", "severity": "high",
#    "is_net_new": true, "fix_available": false, "file": "..."}
#
# `policy` is the dict loaded from policy.json, with keys:
#   "always_block_categories"  -- list of categories that ALWAYS block,
#                                  no matter what else is true
#   "curated_blocking_rules"   -- list of rule_ids allowed to block
#                                  (only relevant for non-SCA findings)
#   "min_blocking_severity"    -- minimum severity for a SAST-style
#                                  finding to be eligible to block
#   "sca_block_severity"       -- exact severity an SCA (trivy) finding
#                                  must be to be eligible to block
#   "sca_requires_fix_available" -- if True, an SCA finding can only
#                                  block when finding["fix_available"]
#                                  is also True
#
# Return the string "block" or "advisory", applying these rules IN
# ORDER (check them top to bottom -- the first rule that applies wins):
#
#   1. If finding["category"] is in policy["always_block_categories"]:
#      -> "block", full stop, regardless of anything else (this is the
#         secret-scanning exception the chapter's Sub-topic 4 covers).
#
#   2. Else if finding["tool"] == "trivy" (an SCA finding):
#      -> "block" only if finding["severity"] == policy["sca_block_severity"]
#         AND finding["fix_available"] == policy["sca_requires_fix_available"]
#      -> otherwise "advisory"
#
#   3. Else (a SAST-style finding, e.g. tool == "semgrep"):
#      -> "block" only if ALL of:
#           - finding["rule_id"] is in policy["curated_blocking_rules"]
#           - severity_at_least(finding["severity"], policy["min_blocking_severity"])
#           - finding["is_net_new"] is True
#      -> otherwise "advisory"
# ---------------------------------------------------------------------------
def classify_finding(finding, policy):
    raise NotImplementedError("TODO 2: implement classify_finding")


# ---------------------------------------------------------------------------
# TODO 3: evaluate_gate
#
# `findings` is the list of finding dicts from findings.json.
# `policy` is the dict from policy.json.
#
# Classify every finding with classify_finding(), then return a dict:
#
#   {
#     "blocking": [list of finding dicts classified as "block"],
#     "advisory": [list of finding dicts classified as "advisory"],
#     "status": "BLOCKED" if the blocking list is non-empty, else "PASS",
#   }
#
# Hint: this is a single pass over `findings`, sorting each one into
# one of two lists based on classify_finding()'s return value.
# ---------------------------------------------------------------------------
def evaluate_gate(findings, policy):
    raise NotImplementedError("TODO 3: implement evaluate_gate")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
