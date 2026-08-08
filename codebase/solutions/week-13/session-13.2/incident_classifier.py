#!/usr/bin/env python3
"""
Incident Statement Classifier -- Session 13.2, Real-World Case Study Day I. Reference solution.

Takes `candidate_statements.json` -- eight claims submitted by different
trainees reviewing the halcyon-retail flash-sale autoscaling incident,
each labeled by its author as "root_cause" or "contributing_factor" --
and flags the same three mistakes this chapter's Sub-topic 1 and 3 warn
about: an unsupported claim, a root cause that's really just a restated
trigger, and a symptom or contributing factor mislabeled as the root
cause.

Three INDEPENDENT checks:

  - MISSING EVIDENCE: any statement (regardless of label) with a blank
    "evidence" field. An unsupported claim isn't analysis, it's a guess.

  - TRIGGER-ONLY ROOT CAUSES: a statement labeled "root_cause" whose
    claim only restates the trigger (mentions traffic/the flash sale)
    without naming any actual mechanism (a metric, a threshold, a
    resource, a mismatch). "It was a flash sale" is a trigger, not a
    root cause -- see this chapter's Sub-topic 1.

  - MISLABELED CONTRIBUTING FACTOR OR SYMPTOM: a statement labeled
    "root_cause" whose claim actually describes a symptom (error rates,
    dashboards) or a contributing factor (missing alerting, missing
    pre-warming) rather than the mechanical root cause itself -- see
    this chapter's Sub-topic 3.

Run it:

    python incident_classifier.py candidate_statements.json
"""

import json
import sys

TRIGGER_PHRASES = [
    "flash sale",
    "traffic spike",
    "lot of traffic",
    "huge traffic",
    "traffic all at once",
]

MECHANISM_KEYWORDS = [
    "metric",
    "threshold",
    "utilization",
    "did not reflect",
    "mismatch",
    "resource",
    "kv-cache",
    "different resources",
]

CONTRIBUTING_OR_SYMPTOM_KEYWORDS = [
    "no gpu-memory alert",
    "no pre-warmed capacity",
    "errors spiked",
    "rate collapsed",
    "wasn't instrumented",
    "5xx",
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: find_missing_evidence
#
# `statements` is the list of dicts from candidate_statements.json, e.g.:
#   {"id": "s1", "author": "trainee-a", "claim": "...",
#    "labeled_as": "root_cause", "evidence": "..."}
#
# Flag any statement (regardless of "labeled_as") whose "evidence" field
# is an empty string.
#
# Return a list of the offending statement dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_missing_evidence(statements):
    return [s for s in statements if s.get("evidence", "") == ""]


# ---------------------------------------------------------------------------
# TODO 2: find_trigger_only_root_causes
#
# `statements` is the list of dicts from candidate_statements.json.
#
# A statement is a TRIGGER-ONLY ROOT CAUSE if ALL of these are true:
#   - its "labeled_as" is "root_cause"
#   - its "claim" (lowercased) contains at least one phrase from
#     TRIGGER_PHRASES
#   - its "claim" (lowercased) contains NONE of the phrases in
#     MECHANISM_KEYWORDS
#
# Return a list of the offending statement dicts, unchanged, in original
# order.
#
# Hint: use `claim.lower()` once, then check phrase membership with `in`.
# ---------------------------------------------------------------------------
def find_trigger_only_root_causes(statements):
    results = []
    for s in statements:
        if s["labeled_as"] != "root_cause":
            continue
        claim = s["claim"].lower()
        has_trigger = any(phrase in claim for phrase in TRIGGER_PHRASES)
        has_mechanism = any(phrase in claim for phrase in MECHANISM_KEYWORDS)
        if has_trigger and not has_mechanism:
            results.append(s)
    return results


# ---------------------------------------------------------------------------
# TODO 3: find_mislabeled_contributing_or_symptom
#
# `statements` is the list of dicts from candidate_statements.json.
#
# A statement is MISLABELED (a symptom or contributing factor dressed up
# as a root cause) if BOTH of these are true:
#   - its "labeled_as" is "root_cause"
#   - its "claim" (lowercased) contains at least one phrase from
#     CONTRIBUTING_OR_SYMPTOM_KEYWORDS
#
# Return a list of the offending statement dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_mislabeled_contributing_or_symptom(statements):
    results = []
    for s in statements:
        if s["labeled_as"] != "root_cause":
            continue
        claim = s["claim"].lower()
        if any(phrase in claim for phrase in CONTRIBUTING_OR_SYMPTOM_KEYWORDS):
            results.append(s)
    return results


# ---------------------------------------------------------------------------
# TODO 4: audit_statements
#
# Combine the three checks above into one report dict:
#   {
#     "missing_evidence": find_missing_evidence(statements),
#     "trigger_only_root_causes": find_trigger_only_root_causes(statements),
#     "mislabeled_contributing_or_symptom": find_mislabeled_contributing_or_symptom(statements),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself.
# ---------------------------------------------------------------------------
def audit_statements(statements):
    return {
        "missing_evidence": find_missing_evidence(statements),
        "trigger_only_root_causes": find_trigger_only_root_causes(statements),
        "mislabeled_contributing_or_symptom": find_mislabeled_contributing_or_symptom(statements),
    }


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(incident, report):
    print(f"Incident statement audit: {incident}")
    print()

    missing = report["missing_evidence"]
    print(f"Statements with missing evidence ({len(missing)}):")
    print("=" * 60)
    if not missing:
        print("  (none)")
    for s in missing:
        print(f"  [{s['id']}/{s['author']}] \"{s['claim']}\"")

    print()
    trigger_only = report["trigger_only_root_causes"]
    print(f"Trigger-only claims mislabeled as root_cause ({len(trigger_only)}):")
    print("=" * 60)
    if not trigger_only:
        print("  (none)")
    for s in trigger_only:
        print(f"  [{s['id']}/{s['author']}] \"{s['claim']}\"")

    print()
    mislabeled = report["mislabeled_contributing_or_symptom"]
    print(f"Symptoms/contributing factors mislabeled as root_cause ({len(mislabeled)}):")
    print("=" * 60)
    if not mislabeled:
        print("  (none)")
    for s in mislabeled:
        print(f"  [{s['id']}/{s['author']}] \"{s['claim']}\"")

    print()
    total_issues = len(missing) + len(trigger_only) + len(mislabeled)
    print("Audit verdict")
    print("=" * 60)
    print(f"Total flagged statements (across all checks): {total_issues}")


def main():
    if len(sys.argv) != 2:
        print("Usage: python incident_classifier.py <candidate_statements.json>")
        return 1

    data = load_json(sys.argv[1])
    statements = data["statements"]

    report = audit_statements(statements)
    print_report(data.get("incident", "unknown"), report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
