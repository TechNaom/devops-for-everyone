#!/usr/bin/env python3
"""
Scope Brief Validator -- Session 13.1, Capstone Kickoff. Reference solution.

See the top-level docstring in the exercise version of this file for the
full problem description.

Run it:

    python scope_validator.py scope_briefs.json
"""

import json
import sys

REQUIRED_FIELDS = [
    "problem_statement",
    "users",
    "in_scope",
    "out_of_scope",
    "milestones",
    "rubric",
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_missing_required_fields(briefs):
    results = []
    for brief in briefs:
        missing = []
        for field in REQUIRED_FIELDS:
            if field == "out_of_scope":
                # Empty out_of_scope is its own separate check (TODO 2) --
                # only flag it here if the key is missing entirely.
                if field not in brief:
                    missing.append(field)
                continue
            if field not in brief:
                missing.append(field)
            elif brief[field] in ("", [], None):
                missing.append(field)
        if missing:
            results.append({"brief_id": brief["brief_id"], "missing": missing})
    return results


def find_empty_out_of_scope(briefs):
    results = []
    for brief in briefs:
        if "out_of_scope" in brief and brief["out_of_scope"] == []:
            results.append(brief)
    return results


def find_non_numeric_rubric_items(briefs):
    results = []
    for brief in briefs:
        rubric = brief.get("rubric", [])
        if not rubric:
            continue
        offending = [item for item in rubric if not any(ch.isdigit() for ch in item)]
        if offending:
            results.append({"brief_id": brief["brief_id"], "items": offending})
    return results


def audit_briefs(briefs):
    return {
        "missing_fields": find_missing_required_fields(briefs),
        "empty_out_of_scope": find_empty_out_of_scope(briefs),
        "non_numeric_rubric": find_non_numeric_rubric_items(briefs),
    }


def print_report(program, report):
    print(f"Scope brief audit: {program}")
    print()

    missing = report["missing_fields"]
    print(f"Briefs with missing/blank required fields ({len(missing)}):")
    print("=" * 60)
    if not missing:
        print("  (none)")
    for m in missing:
        print(f"  [{m['brief_id']}] missing: {', '.join(m['missing'])}")

    print()
    empty = report["empty_out_of_scope"]
    print(f"Briefs with an EMPTY out-of-scope list ({len(empty)}):")
    print("=" * 60)
    if not empty:
        print("  (none)")
    for b in empty:
        print(f"  [{b['brief_id']}] out_of_scope=[] -- no cut decision made")

    print()
    non_numeric = report["non_numeric_rubric"]
    print(f"Briefs with non-numeric ('feeling') rubric items ({len(non_numeric)}):")
    print("=" * 60)
    if not non_numeric:
        print("  (none)")
    for n in non_numeric:
        for item in n["items"]:
            print(f"  [{n['brief_id']}] \"{item}\"")

    print()
    total_issues = len(missing) + len(empty) + len(non_numeric)
    print("Audit verdict")
    print("=" * 60)
    print(f"Total flagged briefs (across all checks): {total_issues}")
    if total_issues:
        print("(Fix every flagged brief before starting a build session against it.)")
    else:
        print("(All briefs are complete, have a named cut list, and a checkable rubric.)")


def main():
    if len(sys.argv) != 2:
        print("Usage: python scope_validator.py <scope_briefs.json>")
        return 1

    data = load_json(sys.argv[1])
    briefs = data["briefs"]

    report = audit_briefs(briefs)
    print_report(data.get("program", "unknown"), report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
