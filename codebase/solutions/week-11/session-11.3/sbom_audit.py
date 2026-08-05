#!/usr/bin/env python3
"""
SBOM Audit Tool -- Session 11.3, Supply Chain Security -- reference solution.

Takes an `sbom_fleet.json` (every shipped artifact and its exact
components, recorded at build time) and a `cve_disclosures.json` (a
list of CVEs with the package/versions they affect and the date they
were disclosed) and reports which shipped artifacts are affected by
each disclosure, and whether that exposure was catchable by a
build-time scanner or is only findable now because the SBOM exists.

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
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


def find_affected_artifacts(sbom_fleet, disclosure):
    matches = []
    for artifact in sbom_fleet.get("artifacts", []):
        for component in artifact.get("components", []):
            if (
                component["name"] == disclosure["package_name"]
                and component["version"] in disclosure["affected_versions"]
            ):
                matches.append({
                    "artifact_id": artifact["artifact_id"],
                    "build_date": artifact["build_date"],
                    "matched_version": component["version"],
                })
                break  # one match per artifact is enough
    return matches


def classify_timing(build_date_str, disclosed_date_str):
    build_date = parse_timestamp(build_date_str)
    disclosed_date = parse_timestamp(disclosed_date_str)
    if disclosed_date <= build_date:
        return "CATCHABLE_AT_BUILD_TIME"
    return "ONLY_DISCOVERABLE_VIA_SBOM_NOW"


def build_audit_report(sbom_fleet, disclosures):
    report = []
    for disclosure in disclosures:
        affected = find_affected_artifacts(sbom_fleet, disclosure)
        for artifact in affected:
            artifact["timing"] = classify_timing(
                artifact["build_date"], disclosure["disclosed_date"]
            )
        report.append({
            "cve_id": disclosure["cve_id"],
            "package_name": disclosure["package_name"],
            "severity": disclosure["severity"],
            "description": disclosure["description"],
            "affected_artifacts": affected,
        })
    return report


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
