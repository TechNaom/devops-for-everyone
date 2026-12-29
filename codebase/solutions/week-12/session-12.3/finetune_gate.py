#!/usr/bin/env python3
"""
Fine-Tune Promotion Gate -- Session 12.3, Fine-Tuning Pipelines in
Production -- reference solution.

Takes eval_results.json (a candidate fine-tune's evaluation results
against the current production champion, broken out per category) and
gate_policy.json (a regression-tolerance policy), and decides whether the
candidate should be PROMOTEd, put on HOLD, or ROLLBACK_CANDIDATE.

Run it:

    python finetune_gate.py eval_results.json gate_policy.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_category_deltas(eval_results):
    deltas = []
    for cat in eval_results["categories"]:
        deltas.append({
            "category": cat["category"],
            "delta": cat["candidate_score"] - cat["champion_score"],
            "is_critical": cat["is_critical"],
            "champion_score": cat["champion_score"],
            "candidate_score": cat["candidate_score"],
        })
    return deltas


def check_critical_regressions(deltas, policy):
    tolerance = policy["max_regression_pct_critical"]
    return [
        d for d in deltas
        if d["is_critical"] and d["delta"] < 0 and abs(d["delta"]) > tolerance
    ]


def check_noncritical_regressions(deltas, policy):
    tolerance = policy["max_regression_pct_noncritical"]
    return [
        d for d in deltas
        if not d["is_critical"] and d["delta"] < 0 and abs(d["delta"]) > tolerance
    ]


def decide_promotion(eval_results, policy):
    deltas = compute_category_deltas(eval_results)
    critical_regressions = check_critical_regressions(deltas, policy)
    noncritical_regressions = check_noncritical_regressions(deltas, policy)

    aggregate_delta = (
        eval_results["overall"]["candidate_score"]
        - eval_results["overall"]["champion_score"]
    )

    # Rule 1: any critical-category regression beyond tolerance is an
    # automatic block, regardless of how good the aggregate looks. This
    # check happens BEFORE the aggregate is even consulted -- a passing
    # aggregate never gets a vote once a critical category has failed.
    if critical_regressions:
        names = ", ".join(
            f"{d['category']} ({d['delta']:+.1f} pts)" for d in critical_regressions
        )
        return {
            "verdict": "ROLLBACK_CANDIDATE",
            "deltas": deltas,
            "critical_regressions": critical_regressions,
            "noncritical_regressions": noncritical_regressions,
            "aggregate_delta": aggregate_delta,
            "reasoning": (
                f"Critical-category regression beyond tolerance: {names}. "
                f"This blocks promotion regardless of the "
                f"{aggregate_delta:+.1f} point aggregate change -- a "
                f"critical-category failure is checked before the "
                f"aggregate and is never overridden by it."
            ),
        }

    # Rule 2: non-critical regressions beyond tolerance don't auto-block,
    # but they're not a clean pass either -- flag for human review.
    if noncritical_regressions:
        names = ", ".join(
            f"{d['category']} ({d['delta']:+.1f} pts)" for d in noncritical_regressions
        )
        return {
            "verdict": "HOLD",
            "deltas": deltas,
            "critical_regressions": critical_regressions,
            "noncritical_regressions": noncritical_regressions,
            "aggregate_delta": aggregate_delta,
            "reasoning": (
                f"No critical-category regressions, but non-critical "
                f"regression(s) beyond tolerance: {names}. Worth a human "
                f"look before promoting."
            ),
        }

    # Rule 3: aggregate must clear the minimum improvement bar.
    if aggregate_delta < policy["min_aggregate_improvement_pct"]:
        return {
            "verdict": "HOLD",
            "deltas": deltas,
            "critical_regressions": critical_regressions,
            "noncritical_regressions": noncritical_regressions,
            "aggregate_delta": aggregate_delta,
            "reasoning": (
                f"No category regressions beyond tolerance, but the "
                f"aggregate delta ({aggregate_delta:+.1f} pts) does not "
                f"clear the required minimum improvement of "
                f"{policy['min_aggregate_improvement_pct']:+.1f} pts."
            ),
        }

    # Rule 4: clean on every check -- promote.
    return {
        "verdict": "PROMOTE",
        "deltas": deltas,
        "critical_regressions": critical_regressions,
        "noncritical_regressions": noncritical_regressions,
        "aggregate_delta": aggregate_delta,
        "reasoning": (
            f"No critical-category regressions, no non-critical "
            f"regressions beyond tolerance, and the aggregate improved by "
            f"{aggregate_delta:+.1f} pts. Clear to promote."
        ),
    }


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise skeleton.
# ---------------------------------------------------------------------------

def print_report(candidate, champion, result):
    print(f"Candidate: {candidate}  vs.  Champion: {champion}")
    print()
    print("Per-category deltas (candidate - champion):")
    print("=" * 70)
    for d in result["deltas"]:
        flag = "CRITICAL" if d["is_critical"] else "        "
        arrow = "v" if d["delta"] < 0 else "^"
        print(f"  [{flag}] {d['category']:<20} "
              f"{d['champion_score']:>6.1f} -> {d['candidate_score']:>6.1f}  "
              f"({arrow}{abs(d['delta']):.1f})")

    print()
    print(f"Aggregate: {result['aggregate_delta']:+.1f} points "
          f"({'improved' if result['aggregate_delta'] >= 0 else 'regressed'})")

    print()
    print("Critical-category regressions beyond tolerance:")
    print("=" * 70)
    if not result["critical_regressions"]:
        print("  (none)")
    for d in result["critical_regressions"]:
        print(f"  {d['category']}: {d['delta']:+.1f} points")

    print()
    print("Non-critical regressions beyond tolerance:")
    print("=" * 70)
    if not result["noncritical_regressions"]:
        print("  (none)")
    for d in result["noncritical_regressions"]:
        print(f"  {d['category']}: {d['delta']:+.1f} points")

    print()
    print("Gate verdict")
    print("=" * 70)
    print(f"Status: {result['verdict']}")
    print(f"Reasoning: {result['reasoning']}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python finetune_gate.py <eval_results.json> <gate_policy.json>")
        return 1

    eval_results = load_json(sys.argv[1])
    policy = load_json(sys.argv[2])

    result = decide_promotion(eval_results, policy)

    print_report(eval_results.get("candidate", "candidate"),
                 eval_results.get("champion", "champion"),
                 result)

    return 0


if __name__ == "__main__":
    sys.exit(main())
