#!/usr/bin/env python3
"""
Instrument an AI Service -- Session 10.6, Week 10 Lab: Mini Build Day.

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


# ---------------------------------------------------------------------------
# TODO 1: compute_golden_signals
#
# `requests` is the full list of request records loaded from
# service_request_log.json.
#
# Return a dict with exactly these keys:
#   - "traffic_total": int -- total number of requests in the batch.
#   - "latency_success_avg_ms": float -- average `latency_ms` across
#     requests where `success` is True. None if there are no successful
#     requests.
#   - "latency_failed_avg_ms": float -- average `latency_ms` across
#     requests where `success` is False. None if there are no failed
#     requests -- do NOT divide by zero.
#   - "error_rate": float -- fraction (0.0-1.0) of requests where
#     `success` is False, out of the total.
#   - "saturation_avg_queue_depth": float -- average
#     `queue_depth_at_arrival` across ALL requests (this is this
#     exercise's saturation proxy -- there's no real running service to
#     poll for queue depth, so the simulated per-request value stands in
#     for it).
#
# This is 10.2's golden-signals argument made concrete: latency for
# successful and failed requests is tracked as two SEPARATE numbers,
# never one blended average -- a fast failure and a slow failure are
# different problems with different causes.
# ---------------------------------------------------------------------------
def compute_golden_signals(requests):
    raise NotImplementedError("TODO 1: implement compute_golden_signals")


# ---------------------------------------------------------------------------
# TODO 2: compute_model_breakdown
#
# `requests` is the full list of request records.
#
# Return a dict keyed by model name. Each value is a dict with exactly
# these keys:
#   - "request_count": int
#   - "latency_p50_ms": the model's median latency, via
#     percentile(sorted_latencies, 50) -- use the provided `percentile`
#     helper above, don't reimplement it.
#   - "latency_p95_ms": via percentile(sorted_latencies, 95)
#   - "total_input_tokens": int -- sum of `input_tokens` for this model
#   - "total_output_tokens": int -- sum of `output_tokens` for this model
#   - "total_cost_usd": float -- sum of `cost_usd` for this model
#   - "quality_ok_rate": float -- fraction (0.0-1.0) of this model's
#     requests where `quality_ok` is True
#
# This is 10.1's aggregation-hides-detail point, made concrete: a single
# blended latency/cost/quality number across every model in the fleet can
# make a fleet look healthy on average while one specific model is
# actually the problem. Group by `model` before computing anything --
# don't compute one number across the whole batch and call it done.
# ---------------------------------------------------------------------------
def compute_model_breakdown(requests):
    raise NotImplementedError("TODO 2: implement compute_model_breakdown")


# ---------------------------------------------------------------------------
# TODO 3: compute_error_budget
#
# `requests` is the full list of request records. `slo_config` is the
# full loaded slo_config.json dict: {"availability_target": ...,
# "quality_target": ...}, each a fraction like 0.99.
#
# Return a dict with exactly two keys, "availability" and "quality",
# each a dict with exactly these keys:
#   - "target": the target fraction from slo_config (unchanged)
#   - "actual": float -- the ACTUAL observed fraction for this SLI.
#     For "availability", that's the fraction of requests where
#     `success` is True. For "quality", that's the fraction of requests
#     where `quality_ok` is True.
#   - "total_requests": int -- len(requests)
#   - "allowed_failures": float -- total_requests * (1 - target). This
#     is the error budget for this window, in requests.
#   - "actual_failures": int -- for "availability", the count of
#     requests where `success` is False. For "quality", the count of
#     requests where `quality_ok` is False.
#   - "budget_consumed_pct": float -- (actual_failures / allowed_failures
#     * 100) if allowed_failures > 0, else (0.0 if actual_failures == 0
#     else float("inf")). Don't divide by zero.
#   - "status": "OK" if actual_failures <= allowed_failures, else
#     "OVER BUDGET"
#
# This is 10.3's error-budget math, computed TWICE -- once for the
# availability SLI and once for the quality SLI -- because 10.4's whole
# argument is that a quality-based SLI is not optional decoration on top
# of an availability SLI, it's an equally real, equally budget-consuming
# signal. A service can post a perfect availability number and still be
# failing the actual thing users care about.
# ---------------------------------------------------------------------------
def compute_error_budget(requests, slo_config):
    raise NotImplementedError("TODO 3: implement compute_error_budget")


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
