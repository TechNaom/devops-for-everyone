#!/usr/bin/env python3
"""
Golden-Path Adoption Analyzer -- Session 9.3, Platform Engineering -- reference solution.

Takes a list of internal services (`services.json`) and the platform's
declared capabilities (`golden_path_capabilities.json`) and reports
adoption rate by service type, distinguishing a genuine capability gap
(the golden path doesn't support this type at all) from an adoption
problem (it's supported, but teams aren't using it anyway).

Run it:

    python golden_path_adoption.py services.json golden_path_capabilities.json [threshold_pct]
"""

import json
import sys

DEFAULT_THRESHOLD_PCT = 50.0


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def adoption_rate_by_type(services):
    counts = {}
    for service in services:
        service_type = service["service_type"]
        stats = counts.setdefault(service_type, {"total": 0, "on_golden_path": 0})
        stats["total"] += 1
        if service["uses_golden_path"]:
            stats["on_golden_path"] += 1

    result = {}
    for service_type, stats in counts.items():
        total = stats["total"]
        on_golden_path = stats["on_golden_path"]
        adoption_pct = round((on_golden_path / total) * 100, 1) if total else 0.0
        result[service_type] = {
            "total": total,
            "on_golden_path": on_golden_path,
            "adoption_pct": adoption_pct,
        }
    return result


def capability_gap_types(capabilities):
    supported = capabilities["supported_service_types"]
    return sorted(
        service_type
        for service_type, info in supported.items()
        if info["supported"] is False
    )


def classify_low_adoption(adoption_by_type, gap_types, threshold_pct=DEFAULT_THRESHOLD_PCT):
    result = {}
    for service_type, stats in adoption_by_type.items():
        if stats["adoption_pct"] < threshold_pct:
            classification = "capability_gap" if service_type in gap_types else "adoption_problem"
            result[service_type] = {
                "total": stats["total"],
                "adoption_pct": stats["adoption_pct"],
                "classification": classification,
            }
    return result


def main():
    if len(sys.argv) not in (3, 4):
        print("Usage: python golden_path_adoption.py <services.json> <golden_path_capabilities.json> [threshold_pct]")
        return 1

    services = load_json(sys.argv[1])
    capabilities = load_json(sys.argv[2])
    threshold_pct = float(sys.argv[3]) if len(sys.argv) == 4 else DEFAULT_THRESHOLD_PCT

    adoption = adoption_rate_by_type(services)
    gap_types = capability_gap_types(capabilities)
    low_adoption = classify_low_adoption(adoption, gap_types, threshold_pct)

    total_services = len(services)
    total_on_path = sum(1 for s in services if s["uses_golden_path"])
    overall_pct = round((total_on_path / total_services) * 100, 1) if total_services else 0.0

    print("Golden-Path Adoption Report")
    print("============================")
    print(f"Overall: {total_on_path}/{total_services} services on the golden path ({overall_pct}%)\n")

    print("Adoption by service type:")
    for service_type in sorted(adoption):
        stats = adoption[service_type]
        flag = "  [NOT SUPPORTED BY GOLDEN PATH]" if service_type in gap_types else ""
        print(f"  {service_type:<15} {stats['on_golden_path']}/{stats['total']}  "
              f"({stats['adoption_pct']}%){flag}")

    print(f"\nLow-adoption findings (below {threshold_pct}% adoption):")
    if not low_adoption:
        print("  None -- every service type clears the threshold.")
    else:
        for service_type in sorted(low_adoption):
            finding = low_adoption[service_type]
            if finding["classification"] == "capability_gap":
                fix = "FIX: build the missing capability -- adoption cannot improve by asking teams to use something that doesn't support their workload."
            else:
                fix = "FIX: this is a usability/awareness/trust problem, not a missing feature -- investigate why teams who COULD use it aren't."
            print(f"  - {service_type}: {finding['adoption_pct']}% adoption "
                  f"({finding['total']} services) -- {finding['classification'].upper()}")
            print(f"      {fix}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
