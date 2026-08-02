#!/usr/bin/env python3
"""
Golden-Path Adoption Analyzer -- Session 9.3, Platform Engineering.

Takes a list of internal services (`services.json` -- each tagged with its
team, service type, and whether it's on the platform's golden path or a
bespoke/custom setup) and the platform's declared capabilities
(`golden_path_capabilities.json` -- which service types the golden path
actually supports today) and reports adoption rate by service type.

The whole point of this exercise: low adoption for a given service type can
mean two very different things, and they need two very different fixes.

  1. CAPABILITY GAP  -- the golden path doesn't support this service type
     at all. No amount of "just use the platform" messaging fixes this --
     the platform team has to go build the missing capability first.

  2. ADOPTION PROBLEM -- the golden path DOES support this service type,
     but teams aren't using it anyway. That's a usability/awareness/trust
     problem with the paved road itself, not a missing feature.

Run it:

    python golden_path_adoption.py services.json golden_path_capabilities.json [threshold_pct]

Example:

    python golden_path_adoption.py services.json golden_path_capabilities.json 50
"""

import json
import sys

DEFAULT_THRESHOLD_PCT = 50.0


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: adoption_rate_by_type
#
# `services` is the loaded list of service dicts from services.json. Each
# dict has at least "service_type" (str) and "uses_golden_path" (bool).
#
# Return a dict keyed by service_type, where each value is a dict:
#   {"total": <int>, "on_golden_path": <int>, "adoption_pct": <float>}
#
# adoption_pct = (on_golden_path / total) * 100, rounded to 1 decimal place.
# If total is 0 for some reason, adoption_pct should be 0.0 (avoid a
# divide-by-zero -- though every service_type in the given data has at
# least one service).
#
# Hint: loop once to build up total/on_golden_path counts per type, then a
# second pass (or do it in the same loop) to compute the percentage.
# ---------------------------------------------------------------------------
def adoption_rate_by_type(services):
    raise NotImplementedError("TODO 1: implement adoption_rate_by_type")


# ---------------------------------------------------------------------------
# TODO 2: capability_gap_types
#
# `capabilities` is the loaded golden_path_capabilities.json dict. It has
# the shape:
#   {"supported_service_types": {
#       "web": {"supported": true, "notes": "..."},
#       "model-serving": {"supported": false, "notes": "..."},
#       ...
#   }}
#
# Return a sorted list of service_type strings where "supported" is
# explicitly False -- these are service types the golden path does not
# support AT ALL, regardless of how many teams of that type exist or how
# low their adoption is.
# ---------------------------------------------------------------------------
def capability_gap_types(capabilities):
    raise NotImplementedError("TODO 2: implement capability_gap_types")


# ---------------------------------------------------------------------------
# TODO 3: classify_low_adoption
#
# `adoption_by_type` is the dict returned by adoption_rate_by_type.
# `gap_types` is the list returned by capability_gap_types.
# `threshold_pct` is a float (e.g. 50.0).
#
# For every service_type whose adoption_pct is STRICTLY BELOW threshold_pct,
# classify why, and return a dict keyed by service_type:
#   {"total": <int>, "adoption_pct": <float>, "classification": <str>}
#
# classification must be exactly one of:
#   "capability_gap"    -- if service_type is in gap_types (the golden path
#                           doesn't support this type at all)
#   "adoption_problem"  -- otherwise (the golden path supports this type,
#                           but teams aren't using it anyway)
#
# Service types at or above threshold_pct should NOT appear in the result
# at all -- this function only reports the low-adoption findings.
# ---------------------------------------------------------------------------
def classify_low_adoption(adoption_by_type, gap_types, threshold_pct=DEFAULT_THRESHOLD_PCT):
    raise NotImplementedError("TODO 3: implement classify_low_adoption")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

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
