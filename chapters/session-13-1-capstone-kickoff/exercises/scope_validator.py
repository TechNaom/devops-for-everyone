#!/usr/bin/env python3
"""
Scope Brief Validator -- Session 13.1, Capstone Kickoff.

Takes `scope_briefs.json` -- a set of capstone scope briefs submitted by
different learners -- and flags the three specific gaps this chapter's
wave-9 failure was built entirely around: missing required fields, an
empty out-of-scope list (the exact breadth-over-depth risk that sank
wave-9), and rubric items that aren't actually checkable ("it works" is
not a rubric item; a number and a fixed test set is).

Three INDEPENDENT checks, mirroring Session 12.1's registry auditor:

  - MISSING REQUIRED FIELDS: a brief missing any of problem_statement,
    users, in_scope, out_of_scope, milestones, or rubric -- or where
    problem_statement is present but blank.

  - EMPTY OUT OF SCOPE: a brief whose out_of_scope list has zero items.
    An empty list doesn't mean "everything is in scope" -- it means
    nobody made the cut decision at all, which is exactly what let
    wave-9 drift into five retrieval strategies and a fine-tuning
    pipeline with nothing finished.

  - NON-NUMERIC RUBRIC ITEMS: a rubric item with no digit in it at all.
    A checkable acceptance bar has a number ("recall@5 >= 0.8"); an
    adjective ("retrieval feels good") is not a rubric item, it's a
    feeling.

Run it:

    python scope_validator.py scope_briefs.json
"""

import json
import re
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


# ---------------------------------------------------------------------------
# TODO 1: find_missing_required_fields
#
# `briefs` is the list of dicts from scope_briefs.json, e.g.:
#   {"brief_id": "brief-corvus-desk", "problem_statement": "...",
#    "users": "...", "in_scope": [...], "out_of_scope": [...],
#    "milestones": [...], "rubric": [...]}
#
# A brief is MISSING REQUIRED FIELDS if either of these is true:
#   (a) any key in REQUIRED_FIELDS is absent from the dict entirely, OR
#   (b) the key is present but its value is "empty" in the falsy sense
#       for its type -- an empty string for problem_statement/users, or
#       an empty list for in_scope/milestones/rubric.
#       (NOTE: out_of_scope being an empty list is its OWN, separate
#       check -- TODO 2 -- so don't flag an empty out_of_scope list here,
#       only flag it here if the KEY ITSELF is missing entirely.)
#
# Return a list of dicts: {"brief_id": ..., "missing": [field, field, ...]}
# for every brief with at least one problem, in original brief order.
# ---------------------------------------------------------------------------
def find_missing_required_fields(briefs):
    raise NotImplementedError("TODO 1: implement find_missing_required_fields")


# ---------------------------------------------------------------------------
# TODO 2: find_empty_out_of_scope
#
# `briefs` is the list of dicts from scope_briefs.json.
#
# A brief has an EMPTY OUT OF SCOPE list if the "out_of_scope" key is
# present AND its value is an empty list. (If the key is missing
# entirely, that's TODO 1's problem, not this one -- don't double-flag.)
#
# Return a list of the offending brief dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_empty_out_of_scope(briefs):
    raise NotImplementedError("TODO 2: implement find_empty_out_of_scope")


# ---------------------------------------------------------------------------
# TODO 3: find_non_numeric_rubric_items
#
# `briefs` is the list of dicts from scope_briefs.json.
#
# For every brief, check each string in its "rubric" list. A rubric item
# is NON-NUMERIC if it contains NO digit characters at all (use a regex
# or `any(ch.isdigit() for ch in item)`).
#
# Return a list of dicts: {"brief_id": ..., "items": [item, item, ...]}
# for every brief with at least one non-numeric rubric item, in original
# brief order. Briefs with an empty rubric list (already caught by
# TODO 1) should NOT appear here.
# ---------------------------------------------------------------------------
def find_non_numeric_rubric_items(briefs):
    raise NotImplementedError("TODO 3: implement find_non_numeric_rubric_items")


# ---------------------------------------------------------------------------
# TODO 4: audit_briefs
#
# Combine the three checks above into one report dict:
#   {
#     "missing_fields": find_missing_required_fields(briefs),
#     "empty_out_of_scope": find_empty_out_of_scope(briefs),
#     "non_numeric_rubric": find_non_numeric_rubric_items(briefs),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself.
# ---------------------------------------------------------------------------
def audit_briefs(briefs):
    raise NotImplementedError("TODO 4: implement audit_briefs")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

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
