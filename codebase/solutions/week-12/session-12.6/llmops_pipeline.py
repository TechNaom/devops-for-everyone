#!/usr/bin/env python3
"""
Mini LLMOps Pipeline: Fine-Tune Trigger -> Eval Gate -> Canary -> Promote --
Session 12.6, Week 12 Lab: Mini Build Day -- reference solution.
"""

import argparse
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_eval_gate(eval_results, promotion_policy):
    critical_tolerance = promotion_policy["eval_gate"]["critical_suite_regression_tolerance_pct"]
    non_critical_tolerance = promotion_policy["eval_gate"]["non_critical_suite_regression_tolerance_pct"]

    suite_results = []
    for suite in eval_results["suites"]:
        candidate_score = suite["candidate_score"]
        champion_score = suite["champion_score"]
        is_critical = suite["is_critical"]

        regression_pct = round((champion_score - candidate_score) * 100, 2)
        tolerance_pct = critical_tolerance if is_critical else non_critical_tolerance
        breached = regression_pct > tolerance_pct

        suite_results.append({
            "suite_name": suite["suite_name"],
            "is_critical": is_critical,
            "candidate_score": candidate_score,
            "champion_score": champion_score,
            "regression_pct": regression_pct,
            "tolerance_pct": tolerance_pct,
            "breached": breached,
        })

    blocking_suites = [s["suite_name"] for s in suite_results if s["breached"]]

    return {
        "verdict": "BLOCK" if blocking_suites else "PASS",
        "suite_results": suite_results,
        "blocking_suites": blocking_suites,
    }


def evaluate_canary_gate(canary_metrics, promotion_policy):
    canary_gate_policy = promotion_policy["canary_gate"]
    segments = canary_metrics["segments"]
    total_requests = sum(s["request_count"] for s in segments)
    duration_hours = canary_metrics["canary_duration_hours"]

    if (
        duration_hours < canary_gate_policy["min_canary_duration_hours"]
        or total_requests < canary_gate_policy["min_total_requests"]
    ):
        return {
            "verdict": "INSUFFICIENT_DATA",
            "total_requests": total_requests,
            "canary_duration_hours": duration_hours,
            "aggregate": {},
            "segment_results": [],
            "breaching_segments": [],
        }

    agg_thresholds = canary_gate_policy["aggregate_thresholds"]
    seg_thresholds = canary_gate_policy["segment_thresholds"]

    weighted_error_rate = round(
        sum(s["error_rate_pct"] * s["request_count"] for s in segments) / total_requests, 4
    )
    weighted_latency = round(
        sum(s["latency_p99_ms"] * s["request_count"] for s in segments) / total_requests, 4
    )
    weighted_cost = round(
        sum(s["cost_per_request_usd"] * s["request_count"] for s in segments) / total_requests, 4
    )

    aggregate_breaches = {
        "error_rate": weighted_error_rate > agg_thresholds["max_error_rate_pct"],
        "latency": weighted_latency > agg_thresholds["max_latency_p99_ms"],
        "cost": weighted_cost > agg_thresholds["max_cost_per_request_usd"],
    }

    segment_results = []
    for s in segments:
        breaches = {
            "error_rate": s["error_rate_pct"] > seg_thresholds["max_error_rate_pct"],
            "latency": s["latency_p99_ms"] > seg_thresholds["max_latency_p99_ms"],
            "cost": s["cost_per_request_usd"] > seg_thresholds["max_cost_per_request_usd"],
        }
        segment_results.append({
            "segment": s["segment"],
            "request_count": s["request_count"],
            "error_rate_pct": s["error_rate_pct"],
            "latency_p99_ms": s["latency_p99_ms"],
            "cost_per_request_usd": s["cost_per_request_usd"],
            "breaches": breaches,
            "breached": any(breaches.values()),
        })

    breaching_segments = [s["segment"] for s in segment_results if s["breached"]]
    aggregate_breached = any(aggregate_breaches.values())

    return {
        "verdict": "BLOCK" if (aggregate_breached or breaching_segments) else "PASS",
        "total_requests": total_requests,
        "canary_duration_hours": duration_hours,
        "aggregate": {
            "error_rate_pct": weighted_error_rate,
            "latency_p99_ms": weighted_latency,
            "cost_per_request_usd": weighted_cost,
            "breaches": aggregate_breaches,
        },
        "segment_results": segment_results,
        "breaching_segments": breaching_segments,
    }


def decide_promotion(eval_gate_result, canary_gate_result, finetune_run):
    reasoning_trail = []

    if eval_gate_result["verdict"] == "BLOCK":
        decision = "HOLD"
        reasoning_trail.append(f"Eval gate verdict: BLOCK.")
        reasoning_trail.append(
            f"Blocking suite(s): {', '.join(eval_gate_result['blocking_suites'])} -- "
            "candidate never reaches canary traffic."
        )
    elif canary_gate_result["verdict"] == "INSUFFICIENT_DATA":
        decision = "HOLD"
        reasoning_trail.append("Eval gate verdict: PASS.")
        reasoning_trail.append(
            f"Canary gate verdict: INSUFFICIENT_DATA -- "
            f"{canary_gate_result['total_requests']} requests over "
            f"{canary_gate_result['canary_duration_hours']}h so far; "
            "not enough duration/sample size yet to decide."
        )
    elif canary_gate_result["verdict"] == "BLOCK":
        decision = "ROLLBACK"
        reasoning_trail.append("Eval gate verdict: PASS.")
        reasoning_trail.append(
            f"Canary gate verdict: BLOCK -- breaching segment(s): "
            f"{', '.join(canary_gate_result['breaching_segments'])}. "
            "Candidate is already receiving live canary traffic; pull it back."
        )
    else:
        decision = "PROMOTE"
        reasoning_trail.append("Eval gate verdict: PASS.")
        reasoning_trail.append("Canary gate verdict: PASS -- aggregate and every segment are within policy.")

    return {
        "run_id": finetune_run["run_id"],
        "candidate_model_id": finetune_run["candidate_model_id"],
        "champion_model_id": finetune_run["champion_model_id"],
        "decision": decision,
        "reasoning_trail": reasoning_trail,
    }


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
