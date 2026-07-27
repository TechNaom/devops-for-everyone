#!/usr/bin/env python3
"""
Infrastructure Drift Detector -- Session 7.1, Why Infrastructure as Code.

Compares a `declared_infra.json` file (what infrastructure is SUPPOSED to
look like -- the source of truth a real IaC tool would apply) against an
`observed_state.json` file (a snapshot of what the cloud provider's API
actually reports right now) and reports every resource that was ADDED,
REMOVED, or MODIFIED.

This is conceptually the same comparison `terraform plan` performs --
declared vs. observed, reconciled into a diff -- without needing Terraform
or a real cloud account. stdlib only.

Run it:

    python drift_detector.py declared_infra.json observed_state.json
"""

import json
import sys

# Tags that, if missing on a resource that's supposed to carry them, make
# cost attribution impossible -- flagged even if nothing else changed.
REQUIRED_TAGS = ("team", "cost-center")

# Resource types where a security-relevant change deserves a DANGEROUS
# severity rather than merely COSMETIC.
SECURITY_SENSITIVE_FIELDS = {
    "public_read": True,     # flipping to True is what we watch for below
}


def load_state(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("resources", {})


# ---------------------------------------------------------------------------
# TODO 1: diff_keys
#
# `declared` and `observed` are dicts keyed by resource name.
# Return (added, removed, common) -- three sets of resource-name strings.
#
#   added   = names present in observed but NOT in declared (click-ops
#             resources nobody wrote down)
#   removed = names present in declared but NOT in observed (something
#             that was supposed to exist and is now gone)
#   common  = names present in BOTH (candidates for field-level drift)
#
# Hint: set(dict.keys()) gives you a set; sets support - and & directly.
# ---------------------------------------------------------------------------
def diff_keys(declared, observed):
    raise NotImplementedError("TODO 1: implement diff_keys")


# ---------------------------------------------------------------------------
# TODO 2: diff_resource
#
# Both arguments are dicts describing the SAME resource (by name), one
# from each file. Return a list of (field_path, declared_value,
# observed_value) tuples for every field that differs -- including
# fields nested one level down (e.g. "tags.cost-center").
#
# A field present in one dict and absent in the other counts as a
# difference too (value shown as None for the side missing it).
#
# Hint: collect the union of both dicts' top-level keys first. For any
# key whose value is a dict on either side, recurse one level by
# comparing the union of THAT nested dict's keys, and record differences
# as "parentkey.childkey". For everything else, a plain != comparison
# is enough.
# ---------------------------------------------------------------------------
def diff_resource(declared_res, observed_res):
    raise NotImplementedError("TODO 2: implement diff_resource")


# ---------------------------------------------------------------------------
# TODO 3: classify_severity
#
# `changes` is the list returned by diff_resource for ONE resource.
# Return "DANGEROUS" if any change looks like a real security or
# cost-attribution risk, "COSMETIC" otherwise.
#
# Rules (any ONE of these makes the whole resource DANGEROUS):
#   - `public_read` changed to True
#   - a field whose name contains "cidr" now includes "0.0.0.0/0" in its
#     observed value where it didn't in its declared value
#   - a field whose name contains "port" gained port 22 in its observed
#     value that wasn't in its declared value
#   - a required tag (see REQUIRED_TAGS) is present in the declared value
#     but missing from the observed value (field name "tags.<tagname>")
#
# Hint: loop over `changes`, check the `field` string for the substrings
# above, and compare the declared/observed values for that entry.
# ---------------------------------------------------------------------------
def classify_severity(changes):
    raise NotImplementedError("TODO 3: implement classify_severity")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def missing_required_tags(resource):
    tags = resource.get("tags", {}) or {}
    return [t for t in REQUIRED_TAGS if t not in tags]


def build_report(declared, observed):
    added, removed, common = diff_keys(declared, observed)
    report = {"added": [], "removed": [], "modified": [], "unchanged": []}

    for name in sorted(added):
        res = observed[name]
        missing = missing_required_tags(res)
        severity = "DANGEROUS" if missing else "COSMETIC"
        report["added"].append({
            "name": name,
            "type": res.get("type", "unknown"),
            "severity": severity,
            "note": (f"untracked resource, no entry in declared_infra.json"
                     + (f"; missing required tags: {', '.join(missing)}" if missing else "")),
        })

    for name in sorted(removed):
        res = declared[name]
        report["removed"].append({
            "name": name,
            "type": res.get("type", "unknown"),
            "severity": "DANGEROUS",
            "note": "declared resource is absent from observed state -- deleted or never created",
        })

    for name in sorted(common):
        changes = diff_resource(declared[name], observed[name])
        if not changes:
            report["unchanged"].append(name)
            continue
        severity = classify_severity(changes)
        report["modified"].append({
            "name": name,
            "type": declared[name].get("type", "unknown"),
            "severity": severity,
            "changes": changes,
        })

    return report


def print_report(report):
    print("Infrastructure Drift Report")
    print("=" * 27)

    if report["added"]:
        print(f"\n+ ADDED ({len(report['added'])})")
        for item in report["added"]:
            print(f"  [{item['severity']:<9}] {item['name']} ({item['type']}) -- {item['note']}")

    if report["removed"]:
        print(f"\n- REMOVED ({len(report['removed'])})")
        for item in report["removed"]:
            print(f"  [{item['severity']:<9}] {item['name']} ({item['type']}) -- {item['note']}")

    if report["modified"]:
        print(f"\n~ MODIFIED ({len(report['modified'])})")
        for item in report["modified"]:
            print(f"  [{item['severity']:<9}] {item['name']} ({item['type']})")
            for field, d_val, o_val in item["changes"]:
                print(f"      {field}: declared={d_val!r}  observed={o_val!r}")

    print(f"\n(unchanged: {len(report['unchanged'])} resource(s))")

    dangerous = sum(1 for item in report["added"] + report["removed"] + report["modified"]
                     if item["severity"] == "DANGEROUS")
    total_findings = len(report["added"]) + len(report["removed"]) + len(report["modified"])
    print("-" * 27)
    print(f"Total findings: {total_findings}  |  Dangerous: {dangerous}  |  "
          f"Cosmetic: {total_findings - dangerous}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python drift_detector.py <declared_infra.json> <observed_state.json>")
        return 1

    declared = load_state(sys.argv[1])
    observed = load_state(sys.argv[2])

    report = build_report(declared, observed)
    print_report(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
