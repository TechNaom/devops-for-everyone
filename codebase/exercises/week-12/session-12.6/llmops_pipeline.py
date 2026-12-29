#!/usr/bin/env python3
"""
Mini LLMOps Pipeline: Fine-Tune Trigger -> Eval Gate -> Canary -> Promote --
Session 12.6, Week 12 Lab: Mini Build Day.

This is the week's synthesis build: one small, connected tool that takes a
candidate fine-tune run through the exact chain Week 12's other five
sessions each built one piece of the argument for --

  - a real registry entry with real lineage for the candidate run (12.1) --
    `finetune_run.json` is that record: a dataset version, a base model, and
    a candidate/champion pair, not a guess about what's currently running,
  - an eval gate that checks EVERY suite, not just the aggregate, and
    blocks on a critical-suite regression regardless of how healthy the
    blended number looks (12.3, and 12.4's "the eval suite itself is
    infrastructure" argument applied here),
  - a canary gate that checks BOTH the blended aggregate AND every
    individual segment, because a canary rollout is a live population, and
    the "who's actually affected?" question RAG/agent infra ops (12.2) and
    Session 11.6's own per-service cost breakdown both raised is exactly
    the same question one layer up: an aggregate canary summary can look
    healthy while one segment is quietly breaching a real threshold, and
  - a final promotion decision -- PROMOTE, HOLD, or ROLLBACK -- with a full
    reasoning trail, the same "retired on paper vs. actually decommissioned"
    honesty Session 12.5 argued a model's lifecycle needs at its other end.

Takes FOUR input files:

  - `finetune_run.json` -- metadata about the candidate fine-tune run:
    `run_id`, `base_model`, `dataset_version`, `candidate_model_id`,
    `champion_model_id`, `trained_at`.
  - `eval_results.json` -- candidate vs. champion scores across several
    named suites, each with an `is_critical` flag. Self-contained for this
    session -- you don't need to have done 12.3's exercise to work through
    this one, though the underlying "an aggregate can hide a critical
    regression" argument is the same one 12.3 built.
  - `canary_metrics.json` -- per-canary-segment metrics for the candidate
    AFTER it clears the eval gate: segments (here, by region) each with
    `request_count`, `error_rate_pct`, `latency_p99_ms`,
    `cost_per_request_usd`, and a `champion_baseline` for comparison.
  - `promotion_policy.json` -- thresholds: eval-gate regression tolerances
    (critical vs. non-critical), canary aggregate thresholds AND
    per-segment thresholds (both have to be checked -- that's the crux of
    this whole session), and a minimum canary duration/sample size before
    a promotion decision is even allowed to be made.

This script computes, in order:

    1. The EVAL GATE result -- PASS or BLOCK, checking every suite against
       its regression tolerance, with a critical-suite regression blocking
       regardless of how healthy the aggregate looks.
    2. The CANARY GATE result -- PASS or BLOCK, checking BOTH the blended,
       request-count-weighted aggregate AND every individual segment
       against policy thresholds, flagging any segment-level breach even
       if the aggregate is comfortably within tolerance.
    3. The final PROMOTION DECISION -- PROMOTE, HOLD, or ROLLBACK, with a
       full reasoning trail explaining exactly which gate(s) drove the
       decision.

Run it:

    python llmops_pipeline.py finetune_run.json eval_results.json canary_metrics.json promotion_policy.json
"""

import argparse
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: evaluate_eval_gate
#
# `eval_results` is the full loaded eval_results.json dict --
# {"run_id": ..., "candidate_model_id": ..., "champion_model_id": ...,
# "evaluated_at": ..., "suites": [{"suite_name": ..., "is_critical": bool,
# "sample_size": int, "candidate_score": float, "champion_score": float}, ...]}.
#
# `promotion_policy` is the full loaded promotion_policy.json dict -- you
# need `promotion_policy["eval_gate"]["critical_suite_regression_tolerance_pct"]`
# and `promotion_policy["eval_gate"]["non_critical_suite_regression_tolerance_pct"]`
# here.
#
# For EVERY suite, compute:
#   - "regression_pct": round((champion_score - candidate_score) * 100, 2)
#     -- a POSITIVE number means the candidate is worse than the champion
#     on this suite (in percentage points); negative or zero means the
#     candidate is equal to or better.
#   - "tolerance_pct": the suite's applicable tolerance -- the CRITICAL
#     tolerance if `is_critical` is True, else the non-critical tolerance.
#   - "breached": True if regression_pct is STRICTLY GREATER than
#     tolerance_pct, else False.
#
# Return a dict with exactly these keys:
#   - "verdict": "BLOCK" if ANY suite has "breached": True, else "PASS"
#   - "suite_results": list[dict] -- one entry per suite (in the order they
#     appeared in eval_results["suites"]), each with "suite_name",
#     "is_critical", "candidate_score", "champion_score", "regression_pct",
#     "tolerance_pct", "breached"
#   - "blocking_suites": list[str] -- suite_name of every suite where
#     "breached" is True (empty list if verdict is "PASS")
#
# This is 12.3's central point, made concrete and self-contained: a
# regression on ONE critical suite has to block promotion regardless of
# what the aggregate says -- and this function never even computes an
# aggregate score, because an aggregate is exactly the number that hid the
# regression in the first place.
# ---------------------------------------------------------------------------
def evaluate_eval_gate(eval_results, promotion_policy):
    raise NotImplementedError("TODO 1: implement evaluate_eval_gate")


# ---------------------------------------------------------------------------
# TODO 2: evaluate_canary_gate
#
# `canary_metrics` is the full loaded canary_metrics.json dict --
# {"run_id": ..., "candidate_model_id": ..., "champion_model_id": ...,
# "canary_started_at": ..., "canary_duration_hours": float,
# "segments": [{"segment": ..., "request_count": int, "error_rate_pct": float,
# "latency_p99_ms": float, "cost_per_request_usd": float,
# "champion_baseline": {...}}, ...]}.
#
# `promotion_policy` is the full loaded promotion_policy.json dict -- you
# need `promotion_policy["canary_gate"]` here: "min_canary_duration_hours",
# "min_total_requests", "aggregate_thresholds" (a dict with
# "max_error_rate_pct", "max_latency_p99_ms", "max_cost_per_request_usd"),
# and "segment_thresholds" (the same three keys, checked per-segment).
#
# Step A -- gate on data sufficiency FIRST:
#   `total_requests` = sum of `request_count` across all segments.
#   If `canary_metrics["canary_duration_hours"]` is less than
#   `min_canary_duration_hours`, OR `total_requests` is less than
#   `min_total_requests`, the canary hasn't run long enough / seen enough
#   traffic to make a promotion decision at all -- return immediately with
#   "verdict": "INSUFFICIENT_DATA" (see the required return shape below;
#   still fill in "total_requests" and "canary_duration_hours", but
#   "aggregate" and "segment_results" can be empty ({} and [] respectively)
#   and "breaching_segments" can be []).
#
# Step B -- compute the BLENDED AGGREGATE, request-count-weighted across
# all segments (this is a real technique for approximating a fleet-wide
# number from per-segment summaries when you don't have raw per-request
# data -- weight each segment's metric by its own request_count):
#   weighted_metric = sum(segment[metric] * segment["request_count"]
#                          for segment in segments) / total_requests
# Compute this for "error_rate_pct", "latency_p99_ms", and
# "cost_per_request_usd". Round each to 4 decimal places. Then check each
# against `aggregate_thresholds` -- build a dict "breaches" with boolean
# keys "error_rate", "latency", "cost" (True if the weighted value is
# STRICTLY GREATER than its threshold).
#
# Step C -- check EVERY segment individually against `segment_thresholds`
# (this is the crux of the whole exercise: never skip this step just
# because the aggregate looks fine). For each segment, build a "breaches"
# dict the same shape as above, and an overall segment "breached" flag
# (True if ANY of error_rate/latency/cost breaches is True for that
# segment).
#
# Return a dict with exactly these keys:
#   - "verdict": "BLOCK" if the aggregate breaches ANY threshold OR any
#     segment breaches ANY threshold, else "PASS"
#   - "total_requests": int
#   - "canary_duration_hours": float, unchanged
#   - "aggregate": {"error_rate_pct": float, "latency_p99_ms": float,
#     "cost_per_request_usd": float, "breaches": {...}}
#   - "segment_results": list[dict] -- one entry per segment (in input
#     order), each with "segment", "request_count", "error_rate_pct",
#     "latency_p99_ms", "cost_per_request_usd", "breaches", "breached"
#   - "breaching_segments": list[str] -- "segment" of every segment where
#     "breached" is True (empty list if none)
#
# The whole point: an aggregate that looks healthy is NOT sufficient
# evidence to promote -- every segment has to clear its own threshold too,
# because a canary rollout is a live population, and "the blended number
# is fine" can be true at the exact same time "one specific slice of real
# traffic is being served badly" is also true.
# ---------------------------------------------------------------------------
def evaluate_canary_gate(canary_metrics, promotion_policy):
    raise NotImplementedError("TODO 2: implement evaluate_canary_gate")


# ---------------------------------------------------------------------------
# TODO 3: decide_promotion
#
# `eval_gate_result` is the dict returned by evaluate_eval_gate (above).
# `canary_gate_result` is the dict returned by evaluate_canary_gate (above).
# `finetune_run` is the full loaded finetune_run.json dict.
#
# Decide the FINAL promotion decision using this logic, in order:
#
#   1. If eval_gate_result["verdict"] == "BLOCK": decision = "HOLD".
#      The candidate never even reaches canary traffic, so there's nothing
#      to roll back -- it's held at the eval gate.
#   2. Else if canary_gate_result["verdict"] == "INSUFFICIENT_DATA":
#      decision = "HOLD". The eval gate passed, but there isn't enough
#      canary duration/sample size yet to make a real decision either way.
#   3. Else if canary_gate_result["verdict"] == "BLOCK": decision =
#      "ROLLBACK". The candidate cleared the eval gate and IS already
#      receiving live canary traffic -- a canary-gate breach means pulling
#      it back, not just declining to promote it.
#   4. Else (both gates PASS): decision = "PROMOTE".
#
# Return a dict with exactly these keys:
#   - "run_id": finetune_run["run_id"]
#   - "candidate_model_id": finetune_run["candidate_model_id"]
#   - "champion_model_id": finetune_run["champion_model_id"]
#   - "decision": one of "PROMOTE" / "HOLD" / "ROLLBACK" (see logic above)
#   - "reasoning_trail": list[str] -- a short, human-readable list of the
#     specific facts that drove the decision. At minimum, include one line
#     naming the eval gate's verdict, one line naming the canary gate's
#     verdict, and (if the decision is HOLD or ROLLBACK) one line naming
#     the SPECIFIC blocking suite(s) or breaching segment(s) responsible --
#     never just "a gate failed" with no specifics. A decision with no
#     traceable reasoning is exactly the "guess about what's running"
#     failure mode Session 12.1 built the registry to prevent.
# ---------------------------------------------------------------------------
def decide_promotion(eval_gate_result, canary_gate_result, finetune_run):
    raise NotImplementedError("TODO 3: implement decide_promotion")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(finetune_run, eval_gate_result, canary_gate_result, promotion_decision):
    print("Mini LLMOps Pipeline: Fine-Tune -> Eval Gate -> Canary -> Promote")
    print("===================================================================")
    print(f"run_id={finetune_run['run_id']}")
    print(f"candidate={finetune_run['candidate_model_id']}  champion={finetune_run['champion_model_id']}")
    print(f"base_model={finetune_run['base_model']}  dataset_version={finetune_run['dataset_version']}")
    print()

    print(f"[1] Eval gate: {eval_gate_result['verdict']}")
    for s in eval_gate_result["suite_results"]:
        flag = " <-- BREACHED" if s["breached"] else ""
        crit = "CRITICAL" if s["is_critical"] else "non-critical"
        print(f"    {s['suite_name']} ({crit}): candidate={s['candidate_score']:.3f} champion={s['champion_score']:.3f} "
              f"regression={s['regression_pct']:.2f}pp (tolerance={s['tolerance_pct']:.1f}pp){flag}")
    print()

    print(f"[2] Canary gate: {canary_gate_result['verdict']}")
    print(f"    total_requests={canary_gate_result['total_requests']}  duration_hours={canary_gate_result['canary_duration_hours']}")
    if canary_gate_result["verdict"] != "INSUFFICIENT_DATA":
        agg = canary_gate_result["aggregate"]
        print(f"    aggregate: error_rate={agg['error_rate_pct']:.2f}%  latency_p99={agg['latency_p99_ms']:.1f}ms  "
              f"cost/req=${agg['cost_per_request_usd']:.4f}  breaches={agg['breaches']}")
        for seg in canary_gate_result["segment_results"]:
            flag = " <-- BREACHED" if seg["breached"] else ""
            print(f"      - {seg['segment']} (n={seg['request_count']}): error_rate={seg['error_rate_pct']:.2f}%  "
                  f"latency_p99={seg['latency_p99_ms']:.1f}ms  cost/req=${seg['cost_per_request_usd']:.4f}  "
                  f"breaches={seg['breaches']}{flag}")
    print()

    print(f"[3] Promotion decision: {promotion_decision['decision']}")
    for line in promotion_decision["reasoning_trail"]:
        print(f"    - {line}")


def main():
    parser = argparse.ArgumentParser(
        description="Run a candidate fine-tune through eval gate -> canary gate -> promotion decision."
    )
    parser.add_argument("finetune_run", help="path to finetune_run.json")
    parser.add_argument("eval_results", help="path to eval_results.json")
    parser.add_argument("canary_metrics", help="path to canary_metrics.json")
    parser.add_argument("promotion_policy", help="path to promotion_policy.json")
    parser.add_argument(
        "--report-out",
        default="llmops_pipeline_report.json",
        help="where to write the full computed report as JSON (default: llmops_pipeline_report.json)",
    )
    args = parser.parse_args()

    finetune_run = load_json(args.finetune_run)
    eval_results = load_json(args.eval_results)
    canary_metrics = load_json(args.canary_metrics)
    promotion_policy = load_json(args.promotion_policy)

    eval_gate_result = evaluate_eval_gate(eval_results, promotion_policy)
    canary_gate_result = evaluate_canary_gate(canary_metrics, promotion_policy)
    promotion_decision = decide_promotion(eval_gate_result, canary_gate_result, finetune_run)

    print_report(finetune_run, eval_gate_result, canary_gate_result, promotion_decision)

    report = {
        "finetune_run": finetune_run,
        "eval_gate": eval_gate_result,
        "canary_gate": canary_gate_result,
        "promotion_decision": promotion_decision,
    }
    with open(args.report_out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    print(f"\nWrote full report to {args.report_out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
