#!/usr/bin/env python3
"""
Eval Pipeline Gate -- Session 12.4, Evaluation Pipelines as Infrastructure. (SOLUTION)

Takes `eval_suite_results.json` -- a set of golden-set suites, each with an
example count, a last-updated date, a pass rate, and the list of product
features it covers -- and `shipped_features.json` -- the product's actual
shipped features and ship dates -- and produces a combined gate verdict:

  1. Which suites are FAILING on pass rate.
  2. Which golden sets are STALE by age.
  3. Which shipped product features have NO suite covering them at all,
     once they've been live past a grace period -- the exact `north-relay`
     gap.

Run it:

    python eval_pipeline_gate.py eval_suite_results.json shipped_features.json
"""

import json
import sys
from datetime import date, datetime

AS_OF = date(2026, 6, 1)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(date_str):
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def find_failing_suites(eval_suite_results):
    return [
        suite for suite in eval_suite_results
        if suite["pass_rate"] < suite["min_required_pass_rate"]
    ]


def find_stale_golden_sets(eval_suite_results, as_of, max_age_days=120):
    stale = []
    for suite in eval_suite_results:
        last_updated = parse_date(suite["golden_set_last_updated"])
        age_days = (as_of - last_updated).days
        if age_days > max_age_days:
            stale.append({
                "suite_name": suite["suite_name"],
                "golden_set_last_updated": suite["golden_set_last_updated"],
                "age_days": age_days,
                "max_age_days": max_age_days,
            })
    return stale


def find_uncovered_shipped_features(eval_suite_results, shipped_features, as_of, min_days_before_flagging=30):
    covered = set()
    for suite in eval_suite_results:
        covered.update(suite["product_features_covered"])

    uncovered = []
    for feature in shipped_features:
        if feature["feature_name"] in covered:
            continue
        shipped_date = parse_date(feature["shipped_date"])
        days_live = (as_of - shipped_date).days
        if days_live > min_days_before_flagging:
            uncovered.append({
                "feature_name": feature["feature_name"],
                "shipped_date": feature["shipped_date"],
                "days_live": days_live,
            })
    return uncovered


def run_eval_gate(eval_suite_results, shipped_features, as_of, max_age_days=120, min_days_before_flagging=30):
    failing_suites = find_failing_suites(eval_suite_results)
    stale_golden_sets = find_stale_golden_sets(eval_suite_results, as_of, max_age_days)
    uncovered_features = find_uncovered_shipped_features(
        eval_suite_results, shipped_features, as_of, min_days_before_flagging
    )

    is_blocked = bool(failing_suites or stale_golden_sets or uncovered_features)

    return {
        "failing_suites": failing_suites,
        "stale_golden_sets": stale_golden_sets,
        "uncovered_features": uncovered_features,
        "status": "BLOCKED" if is_blocked else "PASS",
    }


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
