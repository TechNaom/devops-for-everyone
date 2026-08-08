#!/usr/bin/env python3
"""
"Done" Rubric Checker -- Session 13.6, Capstone Demo Day & Program Wrap. Reference solution.

Takes `capstone_status.json` -- corvus-desk's own M1-M4 rubric status --
and flags the same three things this chapter's Sub-topic 3 was built
entirely around: an unchecked item with no diagnosis, a checked item
with no evidence, and a rubric item with no week reference tying it back
to specific program material.

Three INDEPENDENT checks:

  - UNCHECKED WITHOUT DIAGNOSIS: a rubric item where "checked" is false
    and "diagnosis" is blank. An unchecked box with no explanation is
    just a to-do list; a diagnosis is what makes it useful.

  - CHECKED WITHOUT EVIDENCE: a rubric item where "checked" is true and
    "evidence" is blank. A checked box with no evidence is a claim, not
    a verified fact -- exactly the "mostly attributed" trap Session
    13.4's M3 material warns about, generalized to the whole rubric.

  - MISSING WEEK REFERENCE: a rubric item where "week" is null. Every
    line item on the rubric should tie back to a specific week's
    material -- see this chapter's Sub-topic 3.

Run it:

    python rubric_checker.py capstone_status.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: find_unchecked_without_diagnosis
#
# `rubric` is the list of dicts from capstone_status.json, e.g.:
#   {"item": "M2 zero out-of-allowlist calls", "week": "11.4",
#    "checked": false, "evidence": "", "diagnosis": ""}
#
# Flag an item if BOTH of these are true:
#   - "checked" is False
#   - "diagnosis" is an empty string
#
# Return a list of the offending rubric dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_unchecked_without_diagnosis(rubric):
    return [r for r in rubric if r["checked"] is False and r["diagnosis"] == ""]


# ---------------------------------------------------------------------------
# TODO 2: find_checked_without_evidence
#
# `rubric` is the list of dicts from capstone_status.json.
#
# Flag an item if BOTH of these are true:
#   - "checked" is True
#   - "evidence" is an empty string
#
# Return a list of the offending rubric dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_checked_without_evidence(rubric):
    return [r for r in rubric if r["checked"] is True and r["evidence"] == ""]


# ---------------------------------------------------------------------------
# TODO 3: find_missing_week_reference
#
# `rubric` is the list of dicts from capstone_status.json.
#
# Flag an item if its "week" field is null (None).
#
# Return a list of the offending rubric dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_missing_week_reference(rubric):
    return [r for r in rubric if r["week"] is None]


# ---------------------------------------------------------------------------
# TODO 4: audit_rubric
#
# Combine the three checks above into one report dict:
#   {
#     "unchecked_without_diagnosis": find_unchecked_without_diagnosis(rubric),
#     "checked_without_evidence": find_checked_without_evidence(rubric),
#     "missing_week_reference": find_missing_week_reference(rubric),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself.
# ---------------------------------------------------------------------------
def audit_rubric(rubric):
    return {
        "unchecked_without_diagnosis": find_unchecked_without_diagnosis(rubric),
        "checked_without_evidence": find_checked_without_evidence(rubric),
        "missing_week_reference": find_missing_week_reference(rubric),
    }


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(capstone, report):
    print(f"'Done' rubric audit: {capstone}")
    print()

    undiagnosed = report["unchecked_without_diagnosis"]
    print(f"Unchecked items with no diagnosis ({len(undiagnosed)}):")
    print("=" * 60)
    if not undiagnosed:
        print("  (none)")
    for r in undiagnosed:
        print(f"  [ ] {r['item']}")

    print()
    unverified = report["checked_without_evidence"]
    print(f"Checked items with no evidence ({len(unverified)}):")
    print("=" * 60)
    if not unverified:
        print("  (none)")
    for r in unverified:
        print(f"  [x] {r['item']} -- no evidence field filled in")

    print()
    unreferenced = report["missing_week_reference"]
    print(f"Items with no week reference ({len(unreferenced)}):")
    print("=" * 60)
    if not unreferenced:
        print("  (none)")
    for r in unreferenced:
        print(f"  {r['item']} -- week: null")

    print()
    total_issues = len(undiagnosed) + len(unverified) + len(unreferenced)
    print("Audit verdict")
    print("=" * 60)
    print(f"Total flagged issues: {total_issues}")
    if total_issues:
        print("(This capstone is not actually 'done' by this program's standard yet.)")
    else:
        print("(Every rubric item is either verified-checked or diagnosed-unchecked, with a week reference.)")


def main():
    if len(sys.argv) != 2:
        print("Usage: python rubric_checker.py <capstone_status.json>")
        return 1

    data = load_json(sys.argv[1])
    rubric = data["rubric"]

    report = audit_rubric(rubric)
    print_report(data.get("capstone", "unknown"), report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
