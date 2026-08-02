#!/usr/bin/env python3
"""
Instrument an AI Service -- Session 10.6, Week 10 Lab: Mini Build Day --
reference solution.

This is the week's synthesis build: one small tool that ties together
structured, per-request instrumentation data (10.2), the four golden
signals plus AI-specific signals like per-model latency and token cost
(10.1, 10.2, 10.4), and a first SLO with BOTH an availability-style SLI
and a quality-based SLI, turned into real error-budget math (10.3, 10.4)
-- into one runnable simulation: instrumentation -> golden signals -> SLO
-> error budget, end to end.

Takes:
  - `service_request_log.json` -- a simulated structured log of requests
    to a small AI service. Each entry already carries the fields a real
    instrumentation layer would have captured at call time (10.2's
    argument: capture token counts and cost AT THE CALL, not after the
    fact from a monthly bill): `request_id`, `model`, `latency_ms`,
    `input_tokens`, `output_tokens`, `cost_usd`, `queue_depth_at_arrival`
    (a saturation proxy -- how many requests were already queued when
    this one arrived), `success` (bool -- did the request complete
    without erroring), and `quality_ok` (bool -- a quality-proxy signal:
    did this response pass a downstream faithfulness/relevance check,
    independent of whether it technically succeeded).
  - `slo_config.json` -- `availability_target` and `quality_target`,
    each a fraction like 0.99, defining this service's first SLO.

This script computes, in order:

    1. The four golden signals (10.1, 10.2) across the whole batch --
       traffic, latency (split success vs. failed, never blended),
       error rate, and saturation (approximated here by average queue
       depth at arrival, since there's no real running service to poll).
    2. A PER-MODEL breakdown -- latency p50/p95, token totals, and total
       cost -- because a single blended number across every model in the
       fleet can hide exactly the model that's actually driving a
       problem (10.1's aggregation-hides-detail point, made concrete).
    3. Error-budget consumption against `slo_config.json`'s SLO --
       computed TWICE: once for the traditional availability SLI
       (success rate) and once for the quality-based SLI (quality_ok
       rate). This is the whole point of the exercise -- a service can
       look perfectly healthy on the availability SLI while quietly
       burning through its quality SLI's error budget, and only a
       quality-aware SLO built the way 10.4 argues for would ever catch
       that (10.3's error-budget math, applied to both).

Run it:

    python instrument_ai_service.py service_request_log.json slo_config.json
"""

import argparse
import json
import sys
from math import ceil


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def percentile(sorted_values, pct):
    """Nearest-rank percentile over an already-sorted (ascending) list of
    numbers. Provided for you -- TODO 2 uses this, no need to modify it.

    `pct` is 0-100. Returns None if `sorted_values` is empty.
    """
    if not sorted_values:
        return None
    n = len(sorted_values)
    idx = max(0, min(n - 1, ceil(pct / 100 * n) - 1))
    return sorted_values[idx]


def compute_golden_signals(requests):
    """Compute the four golden signals (10.1, 10.2) across the whole batch.

    Latency for successful and failed requests is tracked as two
    SEPARATE numbers, never one blended average -- a fast failure and a
    slow failure are different problems with different causes. Saturation
    is approximated by the average `queue_depth_at_arrival` across every
    request, standing in for a real service's queue-depth metric.

    Returns a dict with "traffic_total", "latency_success_avg_ms",
    "latency_failed_avg_ms" (either may be None if that bucket is empty),
    "error_rate", and "saturation_avg_queue_depth".
    """
    total = len(requests)
    successes = [r for r in requests if r["success"]]
    failures = [r for r in requests if not r["success"]]

    latency_success_avg = (
        sum(r["latency_ms"] for r in successes) / len(successes) if successes else None
    )
    latency_failed_avg = (
        sum(r["latency_ms"] for r in failures) / len(failures) if failures else None
    )
    error_rate = len(failures) / total if total else 0.0
    saturation_avg = (
        sum(r["queue_depth_at_arrival"] for r in requests) / total if total else 0.0
    )

    return {
        "traffic_total": total,
        "latency_success_avg_ms": latency_success_avg,
        "latency_failed_avg_ms": latency_failed_avg,
        "error_rate": error_rate,
        "saturation_avg_queue_depth": saturation_avg,
    }


def compute_model_breakdown(requests):
    """Compute per-model latency percentiles, token/cost totals, and
    quality rate (10.1, 10.2, 10.4).

    A single blended number across every model in the fleet can hide
    exactly the model that's actually driving a problem -- this groups
    by `model` before computing anything, so no model's behavior gets
    averaged away inside a fleet-wide number.

    Returns a dict keyed by model name, each value a dict with
    "request_count", "latency_p50_ms", "latency_p95_ms",
    "total_input_tokens", "total_output_tokens", "total_cost_usd", and
    "quality_ok_rate".
    """
    by_model = {}
    for r in requests:
        by_model.setdefault(r["model"], []).append(r)

    breakdown = {}
    for model, model_requests in by_model.items():
        count = len(model_requests)
        sorted_latencies = sorted(r["latency_ms"] for r in model_requests)
        quality_ok_count = sum(1 for r in model_requests if r["quality_ok"])

        breakdown[model] = {
            "request_count": count,
            "latency_p50_ms": percentile(sorted_latencies, 50),
            "latency_p95_ms": percentile(sorted_latencies, 95),
            "total_input_tokens": sum(r["input_tokens"] for r in model_requests),
            "total_output_tokens": sum(r["output_tokens"] for r in model_requests),
            "total_cost_usd": sum(r["cost_usd"] for r in model_requests),
            "quality_ok_rate": quality_ok_count / count if count else 0.0,
        }

    return breakdown


def _budget_for_sli(total_requests, target, actual_failures):
    """Shared error-budget math for one SLI -- used by both the
    availability and quality SLIs below, so the arithmetic (and the
    divide-by-zero guard) only lives in one place."""
    allowed_failures = total_requests * (1 - target)
    if allowed_failures > 0:
        budget_consumed_pct = (actual_failures / allowed_failures) * 100
    else:
        budget_consumed_pct = 0.0 if actual_failures == 0 else float("inf")
    status = "OK" if actual_failures <= allowed_failures else "OVER BUDGET"
    return allowed_failures, budget_consumed_pct, status


def compute_error_budget(requests, slo_config):
    """Compute error-budget consumption against the SLO, for BOTH the
    availability SLI and the quality SLI (10.3, 10.4).

    A service can post a perfect availability number and still be
    failing the thing users actually care about -- this is why the
    quality-based SLI gets the exact same error-budget treatment as
    availability, not a secondary, softer check bolted on afterward.

    Returns a dict with "availability" and "quality" keys, each a dict
    with "target", "actual", "total_requests", "allowed_failures",
    "actual_failures", "budget_consumed_pct", and "status".
    """
    total = len(requests)

    availability_target = slo_config["availability_target"]
    availability_failures = sum(1 for r in requests if not r["success"])
    availability_actual = (total - availability_failures) / total if total else 0.0
    avail_allowed, avail_consumed_pct, avail_status = _budget_for_sli(
        total, availability_target, availability_failures
    )

    quality_target = slo_config["quality_target"]
    quality_failures = sum(1 for r in requests if not r["quality_ok"])
    quality_actual = (total - quality_failures) / total if total else 0.0
    qual_allowed, qual_consumed_pct, qual_status = _budget_for_sli(
        total, quality_target, quality_failures
    )

    return {
        "availability": {
            "target": availability_target,
            "actual": availability_actual,
            "total_requests": total,
            "allowed_failures": avail_allowed,
            "actual_failures": availability_failures,
            "budget_consumed_pct": avail_consumed_pct,
            "status": avail_status,
        },
        "quality": {
            "target": quality_target,
            "actual": quality_actual,
            "total_requests": total,
            "allowed_failures": qual_allowed,
            "actual_failures": quality_failures,
            "budget_consumed_pct": qual_consumed_pct,
            "status": qual_status,
        },
    }


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(golden_signals, model_breakdown, error_budget):
    print("AI Service Observability Report")
    print("================================")
    print()
    print("Golden signals:")
    print(f"  Traffic: {golden_signals['traffic_total']} requests")
    la = golden_signals["latency_success_avg_ms"]
    lf = golden_signals["latency_failed_avg_ms"]
    print(f"  Latency (success, avg): {la:.1f} ms" if la is not None else "  Latency (success, avg): n/a")
    print(f"  Latency (failed, avg):  {lf:.1f} ms" if lf is not None else "  Latency (failed, avg):  n/a (no failed requests)")
    print(f"  Error rate: {golden_signals['error_rate'] * 100:.1f}%")
    print(f"  Saturation (avg queue depth at arrival): {golden_signals['saturation_avg_queue_depth']:.2f}")
    print()

    print("Per-model breakdown:")
    for model, stats in model_breakdown.items():
        print(f"  {model} ({stats['request_count']} requests)")
        print(f"    latency p50={stats['latency_p50_ms']}ms p95={stats['latency_p95_ms']}ms")
        print(f"    tokens: {stats['total_input_tokens']} in / {stats['total_output_tokens']} out")
        print(f"    cost: ${stats['total_cost_usd']:.4f}")
        print(f"    quality_ok rate: {stats['quality_ok_rate'] * 100:.1f}%")
    print()

    print("Error budget vs. SLO:")
    for sli_name, sli in error_budget.items():
        print(f"  [{sli_name}] target={sli['target'] * 100:.1f}% actual={sli['actual'] * 100:.1f}%")
        print(f"    allowed_failures={sli['allowed_failures']:.2f}  actual_failures={sli['actual_failures']}")
        print(f"    budget consumed: {sli['budget_consumed_pct']:.1f}%  status={sli['status']}")


def main():
    parser = argparse.ArgumentParser(
        description="Compute golden signals, per-model breakdowns, and SLO error-budget "
                     "consumption for a small AI service's simulated request log."
    )
    parser.add_argument("service_request_log", help="path to service_request_log.json")
    parser.add_argument("slo_config", help="path to slo_config.json")
    parser.add_argument(
        "--report-out",
        default="observability_report.json",
        help="where to write the full computed report as JSON (default: observability_report.json)",
    )
    args = parser.parse_args()

    requests = load_json(args.service_request_log)
    slo_config = load_json(args.slo_config)

    golden_signals = compute_golden_signals(requests)
    model_breakdown = compute_model_breakdown(requests)
    error_budget = compute_error_budget(requests, slo_config)

    print_report(golden_signals, model_breakdown, error_budget)

    report = {
        "golden_signals": golden_signals,
        "model_breakdown": model_breakdown,
        "error_budget": error_budget,
    }
    with open(args.report_out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    print(f"\nWrote full report to {args.report_out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
