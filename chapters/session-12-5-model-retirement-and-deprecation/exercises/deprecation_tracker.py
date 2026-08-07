#!/usr/bin/env python3
"""
Deprecation Tracker -- Session 12.5, Model Retirement & Deprecation.

Takes `model_consumers.json` -- a dependency audit derived from access
logs, listing every consumer that has called every model recently -- and
`deprecation_schedule.json` -- vertex-analytics's schedule of models being
deprecated, each with an announced date, a sunset date, a migration
target, and whether the decommission was actually VERIFIED (serving
capacity confirmed torn down, not just "we stopped developing it").

This script answers the question vertex-analytics's platform team never
asked before the pricing-model-v2 incident:

  - Is anyone still calling a model after its announced sunset date?
    (find_consumers_not_migrated)

  - Of those, which calls are true "zombie traffic" -- happening on a
    model whose decommission was never actually verified, meaning the
    serving capacity was probably still live and technically reachable,
    not just a straggling client retrying against a dead endpoint?
    (find_zombie_traffic)

  - Which models are still inside their notice period and coming up for
    sunset soon, so a real dependency audit can run BEFORE the shutdown
    date, not after? (compute_days_until_sunset)

The core bug in the vertex-analytics story lives entirely in the gap
between these two claims, which sound like they should be the same thing
and are not:

  "the announced sunset date has passed"        <- a claim about a plan
  "the serving endpoint has actually been torn down" <- a claim about reality

`decommission_verified` is the field that keeps those two claims
separate. A model can be past its sunset date on paper and still be
fully reachable and serving real traffic -- that's exactly what happened
to pricing-model-v2 for 11 days.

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
    """Parse a plain 'YYYY-MM-DD' date string into a date object."""
    return date.fromisoformat(s)


def parse_datetime_date(s):
    """Parse an ISO timestamp like '2026-06-18T08:05:00' and return
    just its date() component -- we only ever compare at day granularity
    against sunset_date, which has no time component of its own."""
    return datetime.fromisoformat(s).date()


# ---------------------------------------------------------------------------
# TODO 1: find_consumers_not_migrated
#
# `model_consumers` is the list of consumer records from
# model_consumers.json, each shaped like:
#   {"consumer_name": "revenue-forecast-dashboard", "model_id": "pricing-model-v2",
#    "calls_per_day": 850, "last_called": "2026-06-18T08:05:00"}
#
# `deprecation_schedule` is the list of model records from
# deprecation_schedule.json, each shaped like:
#   {"model_id": "pricing-model-v2", "deprecation_announced_date": "2026-06-01",
#    "sunset_date": "2026-06-15", "migration_target": "pricing-model-v3",
#    "decommission_verified": false}
#
# `as_of` is a date object -- "today," for the purposes of this report.
#
# Return a list of dicts, one per (consumer, model) pair where:
#   1. The model's sunset_date has already passed as of `as_of`
#      (sunset_date <= as_of) -- there's no such thing as "not migrated"
#      for a model whose notice period hasn't even ended yet.
#   2. That consumer's last_called date is AFTER the model's sunset_date.
#
# Each returned dict should have:
#   {"consumer_name": ..., "model_id": ..., "migration_target": ...,
#    "last_called": ..., "sunset_date": ...,
#    "days_past_sunset": <int, last_called date minus sunset_date, in days>}
#
# Hint: build a lookup of model_id -> schedule record first, so you're not
# re-scanning deprecation_schedule for every consumer.
# ---------------------------------------------------------------------------
def find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of):
    raise NotImplementedError("TODO 1: implement find_consumers_not_migrated")


# ---------------------------------------------------------------------------
# TODO 2: find_zombie_traffic
#
# Same shape of inputs as TODO 1. This is the specific bug from the
# vertex-analytics story: a consumer calling a model past its sunset_date
# is only genuine "zombie traffic" -- proof the serving endpoint was
# actually still live and reachable -- if that model's decommission was
# NEVER VERIFIED (decommission_verified is False in the schedule).
#
# If decommission_verified were True, a call reported after the sunset
# date would be suspicious in a different way (a stale log, a client
# retrying against infrastructure that no longer exists) rather than
# proof of a live "zombie" endpoint -- so don't just reuse TODO 1's
# result unfiltered. Only include entries where the model's
# decommission_verified is False.
#
# Return a list of dicts with the same shape as TODO 1's output, plus one
# more field:
#   "estimated_zombie_requests": calls_per_day * days_past_sunset
#
# (This is a simple estimate -- it assumes calls_per_day held roughly
# steady for the whole window between sunset and last_called, which is
# exactly the kind of estimate a real access-log query would replace with
# an actual count.)
# ---------------------------------------------------------------------------
def find_zombie_traffic(model_consumers, deprecation_schedule, as_of):
    raise NotImplementedError("TODO 2: implement find_zombie_traffic")


# ---------------------------------------------------------------------------
# TODO 3: compute_days_until_sunset
#
# `deprecation_schedule` and `as_of` as above.
#
# For every model whose sunset_date is still in the FUTURE relative to
# `as_of` (sunset_date > as_of), return a dict:
#   {"model_id": ..., "sunset_date": ..., "migration_target": ...,
#    "days_until_sunset": <int, sunset_date minus as_of, in days>}
#
# This is the heads-up list: models still inside their notice period,
# where there's still time to run a real dependency audit before
# anybody announces or acts on a shutdown date.
# ---------------------------------------------------------------------------
def compute_days_until_sunset(deprecation_schedule, as_of):
    raise NotImplementedError("TODO 3: implement compute_days_until_sunset")


# ---------------------------------------------------------------------------
# TODO 4: run_deprecation_check
#
# Combine the three functions above into one report dict:
#   {
#     "not_migrated": find_consumers_not_migrated(...),
#     "zombie_traffic": find_zombie_traffic(...),
#     "upcoming_sunsets": compute_days_until_sunset(...),
#   }
# ---------------------------------------------------------------------------
def run_deprecation_check(model_consumers, deprecation_schedule, as_of):
    raise NotImplementedError("TODO 4: implement run_deprecation_check")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
