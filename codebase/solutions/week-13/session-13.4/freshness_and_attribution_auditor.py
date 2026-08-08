#!/usr/bin/env python3
"""
Freshness and Attribution Auditor -- Session 13.4, Case Study Day II +
Build Day II. Reference solution.

Takes `freshness_readings.json` -- a set of retrieval indexes and when
they last updated -- and `usage_log.json` -- a sample token-usage log --
and flags the same things this chapter's meridian-health incident and
M3 cost-attribution bar were built entirely around: stale indexes,
indexes that were never built at all, and usage-log rows with no
attributable team.

Three INDEPENDENT checks:

  - STALE INDEXES: an index whose last_updated timestamp is older than
    its own threshold_hours, as of the given as_of time. This is the
    exact check that would have caught meridian-health's incident on
    day one instead of day nine.

  - MISSING FRESHNESS DATA: an index whose last_updated is null -- it
    has never been built at all, or its freshness has never been
    recorded. This is a MORE severe, DIFFERENT problem than "stale" --
    see this chapter's Sub-topic 1 and Session 12.1's parallel
    stale-vs-missing distinction for registry entries.

  - UNATTRIBUTED USAGE ROWS: a usage-log row whose "team" field is
    blank or the literal string "unknown". M3's acceptance bar requires
    ZERO of these -- a 100% attribution rate, not "mostly."

Run it:

    python freshness_and_attribution_auditor.py freshness_readings.json usage_log.json
"""

import json
import sys
from datetime import datetime


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_dt(dt_str):
    return datetime.fromisoformat(dt_str)


# ---------------------------------------------------------------------------
# TODO 1: find_stale_indexes
#
# `readings` is the list of dicts from freshness_readings.json, e.g.:
#   {"index_name": "corvus-ticket-history-index",
#    "last_updated": "2026-08-05T22:30:00", "threshold_hours": 26}
# `as_of` is a datetime.datetime to measure staleness against.
#
# An index is STALE if BOTH of these are true:
#   - its "last_updated" is NOT null
#   - the number of hours between last_updated and as_of is STRICTLY
#     GREATER THAN its own "threshold_hours"
#
# (An index with last_updated == null is a DIFFERENT, more severe
#  problem -- TODO 2 -- don't flag it here.)
#
# Return a list of the offending reading dicts, unchanged, in original
# order.
#
# Hint: (as_of - parse_dt(entry["last_updated"])).total_seconds() / 3600
# gives you the hour count directly.
# ---------------------------------------------------------------------------
def find_stale_indexes(readings, as_of):
    results = []
    for r in readings:
        if r["last_updated"] is None:
            continue
        hours = (as_of - parse_dt(r["last_updated"])).total_seconds() / 3600
        if hours > r["threshold_hours"]:
            results.append(r)
    return results


# ---------------------------------------------------------------------------
# TODO 2: find_missing_freshness_data
#
# `readings` is the list of dicts from freshness_readings.json.
#
# An index has MISSING FRESHNESS DATA if its "last_updated" is null.
#
# Return a list of the offending reading dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_missing_freshness_data(readings):
    return [r for r in readings if r["last_updated"] is None]


# ---------------------------------------------------------------------------
# TODO 3: find_unattributed_usage_rows
#
# `usage_log` is the list of dicts from usage_log.json, e.g.:
#   {"request_id": "req-004", "team": "", "tokens": 2205}
#
# A row is UNATTRIBUTED if its "team" field is "" (empty string) OR the
# literal string "unknown" (case-sensitive is fine for this exercise).
#
# Return a list of the offending usage_log dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_unattributed_usage_rows(usage_log):
    return [row for row in usage_log if row.get("team") in ("", "unknown")]


# ---------------------------------------------------------------------------
# TODO 4: audit_platform
#
# Combine the three checks above into one report dict:
#   {
#     "stale_indexes": find_stale_indexes(readings, as_of),
#     "missing_freshness_data": find_missing_freshness_data(readings),
#     "unattributed_usage_rows": find_unattributed_usage_rows(usage_log),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself.
# ---------------------------------------------------------------------------
def audit_platform(readings, as_of, usage_log):
    return {
        "stale_indexes": find_stale_indexes(readings, as_of),
        "missing_freshness_data": find_missing_freshness_data(readings),
        "unattributed_usage_rows": find_unattributed_usage_rows(usage_log),
    }


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(as_of, report, usage_log):
    print(f"corvus-desk M3 audit -- as of {as_of.isoformat()}")
    print()

    stale = report["stale_indexes"]
    print(f"Stale indexes ({len(stale)}):")
    print("=" * 60)
    if not stale:
        print("  (none)")
    for r in stale:
        print(f"  [{r['index_name']}] last_updated={r['last_updated']} threshold_hours={r['threshold_hours']}")

    print()
    missing = report["missing_freshness_data"]
    print(f"Indexes with missing freshness data ({len(missing)}):")
    print("=" * 60)
    if not missing:
        print("  (none)")
    for r in missing:
        print(f"  [{r['index_name']}] last_updated=None -- never recorded")

    print()
    unattributed = report["unattributed_usage_rows"]
    print(f"Unattributed usage-log rows ({len(unattributed)}):")
    print("=" * 60)
    if not unattributed:
        print("  (none)")
    for u in unattributed:
        print(f"  [{u['request_id']}] team={u['team']!r} tokens={u['tokens']}")

    print()
    attribution_rate = 1.0 - (len(unattributed) / len(usage_log) if usage_log else 0)
    print("Audit verdict")
    print("=" * 60)
    print(f"Cost-attribution rate: {attribution_rate:.1%} (M3 requires exactly 100%)")
    total_issues = len(stale) + len(missing) + len(unattributed)
    print(f"Total flagged issues: {total_issues}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python freshness_and_attribution_auditor.py <freshness_readings.json> <usage_log.json>")
        return 1

    freshness_data = load_json(sys.argv[1])
    usage_data = load_json(sys.argv[2])

    readings = freshness_data["readings"]
    as_of = parse_dt(freshness_data["as_of"])
    usage_log = usage_data["usage_log"]

    report = audit_platform(readings, as_of, usage_log)
    print_report(as_of, report, usage_log)

    return 0


if __name__ == "__main__":
    sys.exit(main())
