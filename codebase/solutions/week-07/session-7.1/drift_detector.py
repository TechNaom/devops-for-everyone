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
# 1. diff_keys -- which resource names are added, removed, or in both
# ---------------------------------------------------------------------------
def diff_keys(declared, observed):
    """
    `declared` and `observed` are dicts keyed by resource name.
    Returns (added, removed, common) -- three sets of resource-name strings.

    added   = names present in observed but NOT in declared (click-ops
              resources nobody wrote down)
    removed = names present in declared but NOT in observed (something
              that was supposed to exist and is now gone)
    common  = names present in BOTH (candidates for field-level drift)
    """
    declared_names = set(declared.keys())
    observed_names = set(observed.keys())
    added = observed_names - declared_names
    removed = declared_names - observed_names
    common = declared_names & observed_names
    return added, removed, common


# ---------------------------------------------------------------------------
# 2. diff_resource -- field-level changes between one declared/observed pair
# ---------------------------------------------------------------------------
def diff_resource(declared_res, observed_res):
    """
    Both arguments are dicts describing the SAME resource (by name), one
    from each file. Returns a list of (field_path, declared_value,
    observed_value) tuples for every field that differs -- including
    fields nested one level down (e.g. "tags.cost-center").

    A field present in one dict and absent in the other counts as a
    difference too (value shown as None for the side missing it).
    """
    changes = []
    all_keys = set(declared_res.keys()) | set(observed_res.keys())

    for key in sorted(all_keys):
        d_val = declared_res.get(key)
        o_val = observed_res.get(key)

        if isinstance(d_val, dict) or isinstance(o_val, dict):
            d_val = d_val or {}
            o_val = o_val or {}
            nested_keys = set(d_val.keys()) | set(o_val.keys())
            for nk in sorted(nested_keys):
                dnv, onv = d_val.get(nk), o_val.get(nk)
                if dnv != onv:
                    changes.append((f"{key}.{nk}", dnv, onv))
        elif d_val != o_val:
            changes.append((key, d_val, o_val))

    return changes


# ---------------------------------------------------------------------------
# 3. classify_severity -- is this drift cosmetic, or dangerous?
# ---------------------------------------------------------------------------
def classify_severity(changes):
    """
    `changes` is the list returned by diff_resource for ONE resource.
    Returns "DANGEROUS" if any change looks like a real security or
    cost-attribution risk, "COSMETIC" otherwise.

    Rules (any ONE of these makes the whole resource DANGEROUS):
      - `public_read` changed to True
      - `allowed_cidrs` (or any field whose name contains "cidr") now
        includes "0.0.0.0/0" where it didn't before
      - `ingress_ports` (or any field containing "port") gained port 22
      - a required tag (team, cost-center) is present in the declared
        value but missing from the observed value
    """
    for field, d_val, o_val in changes:
        if field == "public_read" and o_val is True and d_val is not True:
            return "DANGEROUS"

        if "cidr" in field.lower():
            o_list = o_val if isinstance(o_val, list) else []
            d_list = d_val if isinstance(d_val, list) else []
            if "0.0.0.0/0" in o_list and "0.0.0.0/0" not in d_list:
                return "DANGEROUS"

        if "port" in field.lower():
            o_list = o_val if isinstance(o_val, list) else []
            d_list = d_val if isinstance(d_val, list) else []
            if 22 in o_list and 22 not in d_list:
                return "DANGEROUS"

        for tag in REQUIRED_TAGS:
            if field == f"tags.{tag}" and d_val is not None and o_val is None:
                return "DANGEROUS"

    return "COSMETIC"


# ---------------------------------------------------------------------------
# Everything below this line is report assembly / CLI -- no TODOs here.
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
