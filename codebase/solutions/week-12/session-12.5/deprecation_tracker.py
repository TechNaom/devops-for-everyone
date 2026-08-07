#!/usr/bin/env python3
"""
Deprecation Tracker -- Session 12.5, Model Retirement & Deprecation --
reference solution.

Takes model_consumers.json (a dependency audit derived from access logs)
and deprecation_schedule.json (vertex-analytics's deprecation schedule)
and reports: consumers still calling a model past its sunset date, which
of those are genuine zombie traffic (decommission never verified), and
which models are still inside their notice period.

Run it:

    python deprecation_tracker.py model_consumers.json deprecation_schedule.json 2026-06-28
"""

import json
import sys
from datetime import date, datetime


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(s):
    return date.fromisoformat(s)


def parse_datetime_date(s):
    return datetime.fromisoformat(s).date()


def _schedule_by_model_id(deprecation_schedule):
    return {m["model_id"]: m for m in deprecation_schedule}


def find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of):
    schedule_by_id = _schedule_by_model_id(deprecation_schedule)
    results = []

    for consumer in model_consumers:
        model_id = consumer["model_id"]
        model = schedule_by_id.get(model_id)
        if model is None:
            continue

        sunset_date = parse_date(model["sunset_date"])
        if sunset_date > as_of:
            # This model's notice period hasn't ended yet -- nothing to
            # flag as "not migrated."
            continue

        last_called = parse_datetime_date(consumer["last_called"])
        if last_called > sunset_date:
            results.append({
                "consumer_name": consumer["consumer_name"],
                "model_id": model_id,
                "migration_target": model["migration_target"],
                "last_called": consumer["last_called"],
                "sunset_date": model["sunset_date"],
                "days_past_sunset": (last_called - sunset_date).days,
            })

    return results


def find_zombie_traffic(model_consumers, deprecation_schedule, as_of):
    schedule_by_id = _schedule_by_model_id(deprecation_schedule)
    not_migrated = find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of)

    results = []
    for entry in not_migrated:
        model = schedule_by_id[entry["model_id"]]
        if model["decommission_verified"] is False:
            zombie_entry = dict(entry)
            # Need calls_per_day, which isn't in the not_migrated entry --
            # look the consumer back up.
            consumer = next(
                c for c in model_consumers
                if c["consumer_name"] == entry["consumer_name"] and c["model_id"] == entry["model_id"]
            )
            zombie_entry["estimated_zombie_requests"] = (
                consumer["calls_per_day"] * entry["days_past_sunset"]
            )
            results.append(zombie_entry)

    return results


def compute_days_until_sunset(deprecation_schedule, as_of):
    results = []
    for model in deprecation_schedule:
        sunset_date = parse_date(model["sunset_date"])
        if sunset_date > as_of:
            results.append({
                "model_id": model["model_id"],
                "sunset_date": model["sunset_date"],
                "migration_target": model["migration_target"],
                "days_until_sunset": (sunset_date - as_of).days,
            })
    return results


def run_deprecation_check(model_consumers, deprecation_schedule, as_of):
    return {
        "not_migrated": find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of),
        "zombie_traffic": find_zombie_traffic(model_consumers, deprecation_schedule, as_of),
        "upcoming_sunsets": compute_days_until_sunset(deprecation_schedule, as_of),
    }


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise skeleton.
# ---------------------------------------------------------------------------

def print_report(as_of, report):
    print(f"Deprecation check as of: {as_of.isoformat()}")
    print()

    print(f"Consumers still calling a model past its sunset date ({len(report['not_migrated'])}):")
    print("=" * 72)
    if not report["not_migrated"]:
        print("  (none)")
    for r in report["not_migrated"]:
        print(f"  {r['consumer_name']:<28} -> {r['model_id']:<18} "
              f"last_called={r['last_called']:<12} sunset={r['sunset_date']} "
              f"({r['days_past_sunset']} day(s) past sunset) "
              f"migrate to: {r['migration_target']}")

    print()
    print(f"Zombie traffic -- decommission never verified ({len(report['zombie_traffic'])}):")
    print("=" * 72)
    if not report["zombie_traffic"]:
        print("  (none)")
    for r in report["zombie_traffic"]:
        print(f"  {r['consumer_name']:<28} -> {r['model_id']:<18} "
              f"~{r['estimated_zombie_requests']} request(s) since sunset "
              f"({r['days_past_sunset']} day(s))")

    print()
    print(f"Upcoming sunsets -- still inside notice period ({len(report['upcoming_sunsets'])}):")
    print("=" * 72)
    if not report["upcoming_sunsets"]:
        print("  (none)")
    for r in report["upcoming_sunsets"]:
        print(f"  {r['model_id']:<18} sunsets {r['sunset_date']} "
              f"({r['days_until_sunset']} day(s) away) -> migrate to: {r['migration_target']}")

    print()
    print("Verdict")
    print("=" * 72)
    if report["zombie_traffic"]:
        print("ACTION REQUIRED: zombie traffic detected on an unverified decommission.")
        print("The endpoint is very likely still live. Verify and tear down serving")
        print("capacity, then re-run this check.")
    elif report["not_migrated"]:
        print("Consumers are calling past-sunset models, but decommission was")
        print("verified for all of them -- investigate as stale logs or retrying")
        print("clients hitting dead infrastructure, not a live endpoint.")
    else:
        print("No consumers calling past-sunset models. Clean.")


def main():
    if len(sys.argv) != 4:
        print("Usage: python deprecation_tracker.py <model_consumers.json> "
              "<deprecation_schedule.json> <as_of YYYY-MM-DD>")
        return 1

    consumers_data = load_json(sys.argv[1])
    schedule_data = load_json(sys.argv[2])
    as_of = parse_date(sys.argv[3])

    model_consumers = consumers_data["consumers"]
    deprecation_schedule = schedule_data["models"]

    report = run_deprecation_check(model_consumers, deprecation_schedule, as_of)

    print_report(as_of, report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
