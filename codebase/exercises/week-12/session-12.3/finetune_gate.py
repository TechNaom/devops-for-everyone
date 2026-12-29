#!/usr/bin/env python3
"""
Fine-Tune Promotion Gate -- Session 12.3, Fine-Tuning Pipelines in Production.

Takes `eval_results.json` -- a candidate fine-tune's evaluation results
against the current production champion, broken out per category -- plus
`gate_policy.json` -- a regression-tolerance policy -- and decides whether
the candidate should be PROMOTEd, put on HOLD, or ROLLBACK_CANDIDATE
(never promoted at all).

This is the script that would have caught ferrovia's mistake. v14's
*aggregate* accuracy (94.2%) genuinely beat v13's (92.1%) -- that number
was not wrong. What a naive, aggregate-only gate misses is that v14
regressed hard on one category, self-harm-adjacent content, from 88%
recall down to 61%, and that category is only ~3% of the eval set's
volume -- nowhere near enough to move the aggregate, but high-stakes
enough that a regression there causes real, immediate harm.

The policy encodes exactly the fix this chapter argues for:

  - Every category's own score delta is checked INDEPENDENTLY of the
    aggregate -- a category flagged `is_critical` gets a much tighter
    regression tolerance than a non-critical one.

  - Critical-category regressions are checked BEFORE the aggregate is
    even consulted, and a passing aggregate NEVER overrides a critical-
    category failure. This is deliberately the same rule-ordering
    discipline Session 11.1 used for secret-scanning findings as an
    always-block exception -- a structural rule that isn't allowed to be
    argued away by a good-looking number anywhere else in the report.

  - Non-critical categories get a looser tolerance -- some regression is
    normal and expected when a retrain trades a little accuracy in one
    area for a lot of accuracy in another; only regression beyond the
    tolerance is flagged.

Run it:

    python finetune_gate.py eval_results.json gate_policy.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: compute_category_deltas
#
# `eval_results` is the full dict loaded from eval_results.json, with a
# "categories" key holding a list of dicts like:
#   {"category": "self-harm-adjacent", "metric": "recall",
#    "champion_score": 88.0, "candidate_score": 61.0, "is_critical": true,
#    "eval_volume_pct": 3}
#
# Return a list of dicts, one per category, each with:
#   {
#     "category": <str>,
#     "delta": <candidate_score - champion_score, a float>,
#     "is_critical": <bool, copied from the input>,
#     "champion_score": <float, copied through>,
#     "candidate_score": <float, copied through>,
#   }
#
# A NEGATIVE delta means the candidate regressed on that category versus
# the champion. Preserve the original category order.
# ---------------------------------------------------------------------------
def compute_category_deltas(eval_results):
    raise NotImplementedError("TODO 1: implement compute_category_deltas")


# ---------------------------------------------------------------------------
# TODO 2: check_critical_regressions
#
# `deltas` is the list returned by compute_category_deltas().
# `policy` is the dict loaded from gate_policy.json, with key
#   "max_regression_pct_critical" -- the maximum number of points a
#   CRITICAL category is allowed to regress by before it's flagged.
#
# Return a list of the delta-dicts (same shape as compute_category_deltas'
# output) for every category where BOTH:
#   - is_critical is True, AND
#   - delta is a regression (negative) whose absolute value EXCEEDS
#     policy["max_regression_pct_critical"]
#
# Example: a critical category with delta = -27.0 and
# max_regression_pct_critical = 2.0 belongs in the returned list, because
# 27.0 > 2.0. A critical category with delta = -1.0 does NOT belong in the
# list (1.0 does not exceed 2.0). A non-critical category never belongs in
# this list no matter how large its regression is -- that's Rule 3's job,
# not this function's.
# ---------------------------------------------------------------------------
def check_critical_regressions(deltas, policy):
    raise NotImplementedError("TODO 2: implement check_critical_regressions")


# ---------------------------------------------------------------------------
# TODO 3: check_noncritical_regressions
#
# Same shape as check_critical_regressions, but for NON-critical
# categories, checked against policy["max_regression_pct_noncritical"].
#
# Return the list of delta-dicts for every category where is_critical is
# False AND the regression (negative delta) exceeds
# policy["max_regression_pct_noncritical"] in absolute value.
# ---------------------------------------------------------------------------
def check_noncritical_regressions(deltas, policy):
    raise NotImplementedError("TODO 3: implement check_noncritical_regressions")


# ---------------------------------------------------------------------------
# TODO 4: decide_promotion
#
# `eval_results` is the full dict from eval_results.json (has an
# "overall" key with "champion_score" and "candidate_score").
# `policy` is the dict from gate_policy.json.
#
# Build the full picture and decide the verdict, applying these checks
# IN ORDER -- the first one that applies wins, exactly mirroring the
# rule-ordering discipline from Session 11.1's classify_finding():
#
#   1. Compute deltas with compute_category_deltas().
#   2. Check for critical-category regressions with
#      check_critical_regressions(). If the returned list is non-empty,
#      the verdict is "ROLLBACK_CANDIDATE" -- full stop. This must be
#      decided BEFORE step 4 (the aggregate check) is ever reached. A
#      good aggregate number does not get a vote once a critical
#      category has failed -- this is the exact rule that would have
#      caught ferrovia's v14 before it ever reached production.
#   3. Else, check for non-critical regressions with
#      check_noncritical_regressions(). If the returned list is
#      non-empty, the verdict is "HOLD" -- worth a human look, but not
#      an automatic rollback the way a critical failure is.
#   4. Else, compute the aggregate delta
#      (eval_results["overall"]["candidate_score"] -
#       eval_results["overall"]["champion_score"]). If it's LESS than
#      policy["min_aggregate_improvement_pct"], the verdict is "HOLD".
#   5. Else, the verdict is "PROMOTE".
#
# Return a dict:
#   {
#     "verdict": "PROMOTE" | "HOLD" | "ROLLBACK_CANDIDATE",
#     "deltas": <the full list from compute_category_deltas()>,
#     "critical_regressions": <the list from check_critical_regressions()>,
#     "noncritical_regressions": <the list from check_noncritical_regressions()>,
#     "aggregate_delta": <candidate_score - champion_score, a float>,
#     "reasoning": <a short string explaining which rule decided the verdict>,
#   }
# ---------------------------------------------------------------------------
def decide_promotion(eval_results, policy):
    raise NotImplementedError("TODO 4: implement decide_promotion")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
