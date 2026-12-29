#!/usr/bin/env python3
"""
Eval Pipeline Gate -- Session 12.4, Evaluation Pipelines as Infrastructure.

Takes `eval_suite_results.json` -- a set of golden-set suites, each with an
example count, a last-updated date, a pass rate, and the list of product
features it covers -- and `shipped_features.json` -- the product's actual
shipped features and ship dates -- and produces a combined gate verdict:

  1. Which suites are FAILING on pass rate (the obvious kind of eval
     failure everyone already checks for).
  2. Which golden sets are STALE by age (haven't been updated recently
     enough to be trusted, independent of how well they currently score).
  3. Which shipped product features have NO suite covering them at all,
     once they've been live past a grace period -- the exact `north-relay`
     gap: a feature can ship, run in production for weeks, and never once
     be represented in the eval suite, with nothing in a pass-rate-only
     view ever showing that gap.

This chapter's whole argument is that a pipeline reporting 100% green on
every suite that EXISTS can still be blind to an entire product surface --
so this gate treats a failing suite, a stale golden set, and an uncovered
shipped feature as equally real reasons to block, not just the first one.

Run it:

    python eval_pipeline_gate.py eval_suite_results.json shipped_features.json
"""

import json
import sys
from datetime import date, datetime

# The pipeline's "current run" date -- fixed here (rather than reading the
# real system clock) so this exercise's output is reproducible no matter
# when you actually run it.
AS_OF = date(2026, 6, 1)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d").date()


# ---------------------------------------------------------------------------
# TODO 1: find_failing_suites
#
# `eval_suite_results` is the list of suite dicts from eval_suite_results.json
# (each has "suite_name", "pass_rate", "min_required_pass_rate", among other
# fields).
#
# Return a list of suite dicts where suite["pass_rate"] is strictly less
# than suite["min_required_pass_rate"] -- the ordinary, already-obvious
# kind of eval failure: the candidate simply didn't score well enough.
# ---------------------------------------------------------------------------
def find_failing_suites(eval_suite_results):
    raise NotImplementedError("TODO 1: implement find_failing_suites")


# ---------------------------------------------------------------------------
# TODO 2: find_stale_golden_sets
#
# `eval_suite_results` is the list of suite dicts.
# `as_of` is a datetime.date -- the pipeline's "current run" date.
# `max_age_days` is an int (default 120).
#
# For each suite, compute how many days old its golden set is:
#   (as_of - parse_date(suite["golden_set_last_updated"])).days
#
# Return a list of dicts, one per suite whose golden set is OLDER than
# max_age_days, each with:
#   {"suite_name": ..., "golden_set_last_updated": ...,
#    "age_days": <int>, "max_age_days": max_age_days}
#
# This is Sub-topic 2's age-based staleness, made concrete: a golden set
# can be flagged here even if its suite is currently passing cleanly --
# staleness is a risk about the golden set itself, separate from whether
# the candidate happens to score well against it today.
# ---------------------------------------------------------------------------
def find_stale_golden_sets(eval_suite_results, as_of, max_age_days=120):
    raise NotImplementedError("TODO 2: implement find_stale_golden_sets")


# ---------------------------------------------------------------------------
# TODO 3: find_uncovered_shipped_features
#
# `eval_suite_results` is the list of suite dicts (each has
# "product_features_covered", a list of feature-name strings).
# `shipped_features` is the list of feature dicts from shipped_features.json
# (each has "feature_name" and "shipped_date").
# `as_of` is a datetime.date.
# `min_days_before_flagging` is an int (default 30) -- the grace period.
#
# First, build the set of ALL feature names covered by ANY suite (union
# every suite's product_features_covered list).
#
# Then, for each shipped feature:
#   - if its feature_name is NOT in that covered set, AND
#   - (as_of - parse_date(feature["shipped_date"])).days > min_days_before_flagging
#   -> it's an uncovered gap. Include it.
#
# Return a list of dicts, one per uncovered-and-past-grace-period feature:
#   {"feature_name": ..., "shipped_date": ..., "days_live": <int>}
#
# This is the exact `north-relay` gap: a shipped feature with zero
# representative golden-set examples, live long enough that "we just
# haven't gotten to it yet" has stopped being a good excuse.
# ---------------------------------------------------------------------------
def find_uncovered_shipped_features(eval_suite_results, shipped_features, as_of, min_days_before_flagging=30):
    raise NotImplementedError("TODO 3: implement find_uncovered_shipped_features")


# ---------------------------------------------------------------------------
# TODO 4: run_eval_gate
#
# `eval_suite_results` is the list of suite dicts.
# `shipped_features` is the list of feature dicts.
# `as_of` is a datetime.date.
# `max_age_days` and `min_days_before_flagging` are passed through to the
# functions above (defaults 120 and 30).
#
# Call all three functions above and combine their results into one dict:
#
#   {
#     "failing_suites": <result of find_failing_suites(...)>,
#     "stale_golden_sets": <result of find_stale_golden_sets(...)>,
#     "uncovered_features": <result of find_uncovered_shipped_features(...)>,
#     "status": "BLOCKED" if ANY of the three lists is non-empty, else "PASS",
#   }
#
# This chapter's whole point: a failing suite, a stale golden set, and an
# uncovered shipped feature are ALL equally real reasons to block a
# release -- not just the first one. A pipeline that only checks pass
# rates would have reported north-relay's release as clean.
# ---------------------------------------------------------------------------
def run_eval_gate(eval_suite_results, shipped_features, as_of, max_age_days=120, min_days_before_flagging=30):
    raise NotImplementedError("TODO 4: implement run_eval_gate")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(report, as_of):
    print("Eval Pipeline Gate Report")
    print("==========================")
    print(f"As of: {as_of.isoformat()}")

    print(f"\nFailing suites ({len(report['failing_suites'])}):")
    print("-" * 60)
    if not report["failing_suites"]:
        print("  (none)")
    for s in report["failing_suites"]:
        print(f"  - {s['suite_name']}: pass_rate={s['pass_rate']:.2f} "
              f"< required={s['min_required_pass_rate']:.2f}")

    print(f"\nStale golden sets ({len(report['stale_golden_sets'])}):")
    print("-" * 60)
    if not report["stale_golden_sets"]:
        print("  (none)")
    for g in report["stale_golden_sets"]:
        print(f"  - {g['suite_name']}: last updated {g['golden_set_last_updated']} "
              f"({g['age_days']} days old, max allowed {g['max_age_days']})")

    print(f"\nUncovered shipped features ({len(report['uncovered_features'])}):")
    print("-" * 60)
    if not report["uncovered_features"]:
        print("  (none)")
    for f in report["uncovered_features"]:
        print(f"  - {f['feature_name']}: shipped {f['shipped_date']} "
              f"({f['days_live']} days live, no suite covers it)")

    print("\n==========================")
    print(f"Gate verdict: {report['status']}")
    if report["status"] == "BLOCKED":
        print("(At least one of: a failing suite, a stale golden set, or an")
        print(" uncovered shipped feature. All three are treated as equally")
        print(" real blockers -- this is exactly the check north-relay's")
        print(" pass-rate-only process never had.)")
    else:
        print("(No failing suites, no stale golden sets, no uncovered")
        print(" shipped features past their grace period.)")


def main():
    if len(sys.argv) != 3:
        print("Usage: python eval_pipeline_gate.py <eval_suite_results.json> <shipped_features.json>")
        return 1

    suite_data = load_json(sys.argv[1])
    feature_data = load_json(sys.argv[2])

    eval_suite_results = suite_data["suites"]
    shipped_features = feature_data["features"]

    report = run_eval_gate(eval_suite_results, shipped_features, AS_OF)
    print_report(report, AS_OF)

    return 0


if __name__ == "__main__":
    sys.exit(main())
