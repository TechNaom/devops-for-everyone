#!/usr/bin/env python3
"""
SBOM Audit Tool -- Session 11.3, Supply Chain Security.

Dependency scanning tells you what's vulnerable *right now, against
what's known today*. It cannot tell you anything about a CVE that gets
disclosed next month, next year, or the day after your last scan --
because on scan day, that CVE simply didn't exist in any database yet.

A Software Bill of Materials (SBOM) answers a different, durable
question: "exactly which components, at which versions, are in THIS
build" -- recorded once, at build time, and kept. When a new CVE is
disclosed later, you don't need to re-scan source code or dig through
old lockfiles across every artifact you've ever shipped. You grep the
SBOMs you already have.

This script takes a `sbom_fleet.json` (every artifact your org has
shipped, and the exact components in each one, recorded at build time)
and a `cve_disclosures.json` (a list of CVEs, each with the package and
versions it affects, and the date it was disclosed) and:

  1. finds every shipped artifact whose SBOM contains a component
     matching a given disclosure's affected package + version
  2. classifies each match: was this CVE disclosed BEFORE that
     artifact's build date (meaning a build-time scanner really could
     have caught it, if anyone had one running) or AFTER (meaning no
     scanner on Earth could have caught it that day -- the SBOM is the
     only reason you can find it now at all)
  3. builds a full audit report across every disclosure and every
     artifact in the fleet

Run it:

    python sbom_audit.py sbom_fleet.json cve_disclosures.json
"""

import json
import sys
from datetime import datetime


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_timestamp(iso_string):
    # Accepts "...Z" suffix (UTC) the way the sample data uses it.
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------
# TODO 1: find_affected_artifacts
#
# `sbom_fleet` is the loaded sbom_fleet.json dict -- it has an
# "artifacts" list; each artifact has "artifact_id", "build_date", and a
# "components" list of {"name", "version", "ecosystem"}.
#
# `disclosure` is one entry from cve_disclosures.json's "disclosures"
# list -- it has "package_name" and "affected_versions" (a list of exact
# version strings this CVE applies to).
#
# Return a list of dicts, one per artifact that contains a component
# whose "name" matches disclosure["package_name"] AND whose "version" is
# in disclosure["affected_versions"]. Each dict should have:
#   {"artifact_id": ..., "build_date": ..., "matched_version": ...}
#
# An artifact with NO matching component should not appear in the
# result at all -- this is exactly what makes an SBOM audit useful: it's
# a targeted list of exactly what's exposed, not a "checked everything,
# found nothing" wall of noise.
# ---------------------------------------------------------------------------
def find_affected_artifacts(sbom_fleet, disclosure):
    raise NotImplementedError("TODO 1: implement find_affected_artifacts")


# ---------------------------------------------------------------------------
# TODO 2: classify_timing
#
# `build_date_str` and `disclosed_date_str` are both ISO 8601 timestamp
# strings (parseable with parse_timestamp above).
#
# Return one of two exact strings:
#   - "CATCHABLE_AT_BUILD_TIME" if the CVE was ALREADY disclosed on or
#     before the artifact's build date -- meaning a dependency scanner
#     running at build time genuinely could have flagged it, if the team
#     had one wired in and it was checking against an up-to-date feed.
#   - "ONLY_DISCOVERABLE_VIA_SBOM_NOW" if the CVE was disclosed AFTER
#     the artifact's build date -- meaning no scanner, run at any point
#     before or during that build, could possibly have known about a
#     vulnerability that hadn't been disclosed yet. The SBOM recorded
#     at build time is the ONLY reason this artifact can be found today.
#
# Hint: parse both timestamps and compare them directly.
# ---------------------------------------------------------------------------
def classify_timing(build_date_str, disclosed_date_str):
    raise NotImplementedError("TODO 2: implement classify_timing")


# ---------------------------------------------------------------------------
# TODO 3: build_audit_report
#
# `sbom_fleet` and `disclosures` (the loaded "disclosures" list from
# cve_disclosures.json) are given.
#
# For every disclosure, find its affected artifacts (call
# find_affected_artifacts), and for each affected artifact, classify the
# timing (call classify_timing) and attach it to that artifact's entry
# under the key "timing".
#
# Return a list of dicts, one per disclosure, in the same order as
# `disclosures`:
#   {
#     "cve_id": ...,
#     "package_name": ...,
#     "severity": ...,
#     "description": ...,
#     "affected_artifacts": [
#        {"artifact_id": ..., "build_date": ..., "matched_version": ...,
#         "timing": "CATCHABLE_AT_BUILD_TIME" or "ONLY_DISCOVERABLE_VIA_SBOM_NOW"},
#        ...
#     ]
#   }
#
# A disclosure with zero affected artifacts should still appear in the
# report, with an empty "affected_artifacts" list -- absence of exposure
# is itself a real, reportable finding, not something to hide.
# ---------------------------------------------------------------------------
def build_audit_report(sbom_fleet, disclosures):
    raise NotImplementedError("TODO 3: implement build_audit_report")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) != 3:
        print("Usage: python sbom_audit.py <sbom_fleet.json> <cve_disclosures.json>")
        return 1

    sbom_fleet = load_json(sys.argv[1])
    disclosures = load_json(sys.argv[2])["disclosures"]

    report = build_audit_report(sbom_fleet, disclosures)

    print("SBOM Audit Report")
    print("==================")
    print(f"Artifacts in fleet: {len(sbom_fleet.get('artifacts', []))}")
    print(f"CVE disclosures checked: {len(disclosures)}")
    print()

    for entry in report:
        print(f"{entry['cve_id']}  [{entry['severity']}]  package: {entry['package_name']}")
        print(f"  {entry['description']}")
        affected = entry["affected_artifacts"]
        if not affected:
            print("  No shipped artifacts in the fleet are affected.")
        else:
            print(f"  {len(affected)} shipped artifact(s) affected:")
            for a in affected:
                print(f"    - {a['artifact_id']} (built {a['build_date']}, "
                      f"version {a['matched_version']}) -- {a['timing']}")
        print()

    catchable = sum(
        1 for entry in report for a in entry["affected_artifacts"]
        if a["timing"] == "CATCHABLE_AT_BUILD_TIME"
    )
    post_ship = sum(
        1 for entry in report for a in entry["affected_artifacts"]
        if a["timing"] == "ONLY_DISCOVERABLE_VIA_SBOM_NOW"
    )
    print("Summary")
    print("-------")
    print(f"  Matches that a build-time scanner could have caught: {catchable}")
    print(f"  Matches only findable now because the SBOM exists:   {post_ship}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
