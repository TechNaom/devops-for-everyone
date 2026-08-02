#!/usr/bin/env python3
"""
AI Observability Anomaly Detector -- Session 10.4, Observability for AI Systems
-- reference solution.

Takes `daily_metrics.json` and flags three kinds of anomaly that ordinary
golden-signal dashboards (error rate, overall latency, traffic) can miss
entirely: token-cost anomalies, per-model latency regressions, and
quality-proxy (regeneration_rate) anomalies.

Run it:

    python ai_observability_anomaly_detector.py daily_metrics.json
"""

import json
import sys

DEFAULT_BASELINE_WINDOW_DAYS = 4
TOKEN_COST_TOLERANCE = 1.5
LATENCY_TOLERANCE = 1.6
QUALITY_PROXY_TOLERANCE = 2.0
GOLDEN_SIGNAL_NORMAL_TOLERANCE = 1.25


def load_metrics(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def average(values):
    return sum(values) / len(values)


def _within_tolerance(value, baseline, tolerance):
    if baseline == 0:
        return value == 0
    return value <= baseline * tolerance


def _golden_signals_normal(day, baseline_error_rate, baseline_overall_p99, baseline_requests):
    return (
        _within_tolerance(day["error_rate"], baseline_error_rate, GOLDEN_SIGNAL_NORMAL_TOLERANCE)
        and _within_tolerance(day["overall_p99_ms"], baseline_overall_p99, GOLDEN_SIGNAL_NORMAL_TOLERANCE)
        and _within_tolerance(day["request_count"], baseline_requests, GOLDEN_SIGNAL_NORMAL_TOLERANCE)
    )


def detect_token_cost_anomalies(days, baseline_days):
    baseline_slice = days[:baseline_days]
    baseline_avg_tokens = average([d["avg_tokens_per_request"] for d in baseline_slice])
    baseline_error_rate = average([d["error_rate"] for d in baseline_slice])
    baseline_overall_p99 = average([d["overall_p99_ms"] for d in baseline_slice])
    baseline_requests = average([d["request_count"] for d in baseline_slice])

    anomalies = []
    for day in days[baseline_days:]:
        value = day["avg_tokens_per_request"]
        if value > baseline_avg_tokens * TOKEN_COST_TOLERANCE:
            anomalies.append({
                "date": day["date"],
                "avg_tokens_per_request": value,
                "baseline_avg_tokens": baseline_avg_tokens,
                "ratio": value / baseline_avg_tokens,
                "golden_signals_normal": _golden_signals_normal(
                    day, baseline_error_rate, baseline_overall_p99, baseline_requests
                ),
            })
    return anomalies


def detect_model_latency_regressions(days, baseline_days):
    baseline_slice = days[:baseline_days]

    model_names = set()
    for day in days:
        model_names.update(day.get("latency_by_model", {}).keys())

    baseline_p99_by_model = {}
    for model in model_names:
        samples = [
            d["latency_by_model"][model]["p99_ms"]
            for d in baseline_slice
            if model in d.get("latency_by_model", {})
        ]
        if samples:
            baseline_p99_by_model[model] = average(samples)

    regressions = []
    for day in days[baseline_days:]:
        for model, stats in day.get("latency_by_model", {}).items():
            baseline_p99 = baseline_p99_by_model.get(model)
            if baseline_p99 is None:
                continue
            p99 = stats["p99_ms"]
            if p99 > baseline_p99 * LATENCY_TOLERANCE:
                regressions.append({
                    "date": day["date"],
                    "model": model,
                    "p99_ms": p99,
                    "baseline_p99_ms": baseline_p99,
                    "ratio": p99 / baseline_p99,
                    "overall_p99_ms": day["overall_p99_ms"],
                })
    return regressions


def detect_quality_proxy_anomalies(days, baseline_days):
    baseline_slice = days[:baseline_days]
    baseline_regen = average([d["regeneration_rate"] for d in baseline_slice])
    baseline_error_rate = average([d["error_rate"] for d in baseline_slice])
    baseline_overall_p99 = average([d["overall_p99_ms"] for d in baseline_slice])
    baseline_requests = average([d["request_count"] for d in baseline_slice])

    anomalies = []
    for day in days[baseline_days:]:
        value = day["regeneration_rate"]
        if value > baseline_regen * QUALITY_PROXY_TOLERANCE:
            anomalies.append({
                "date": day["date"],
                "regeneration_rate": value,
                "baseline_regeneration_rate": baseline_regen,
                "ratio": value / baseline_regen,
                "golden_signals_normal": _golden_signals_normal(
                    day, baseline_error_rate, baseline_overall_p99, baseline_requests
                ),
            })
    return anomalies


def print_report(days, baseline_days, token_anomalies, latency_regressions, quality_anomalies):
    print("AI Observability Anomaly Report")
    print("================================")
    print(f"Days analyzed: {len(days)}  (baseline window: first {baseline_days} days)\n")

    print("1. TOKEN-COST ANOMALIES")
    print("------------------------")
    if not token_anomalies:
        print("  none detected\n")
    else:
        for a in token_anomalies:
            normal_note = (
                "traditional golden signals (error rate, overall latency, traffic) "
                "were ALL NORMAL this day -- this anomaly would have been invisible "
                "to a standard dashboard."
                if a["golden_signals_normal"]
                else "at least one traditional golden signal was also abnormal this day."
            )
            print(f"  {a['date']}: avg_tokens_per_request={a['avg_tokens_per_request']:.0f} "
                  f"(baseline={a['baseline_avg_tokens']:.0f}, {a['ratio']:.2f}x)")
            print(f"    -> {normal_note}")
        print()

    print("2. PER-MODEL LATENCY REGRESSIONS")
    print("----------------------------------")
    if not latency_regressions:
        print("  none detected\n")
    else:
        for r in latency_regressions:
            print(f"  {r['date']}: model={r['model']}  p99={r['p99_ms']:.0f}ms "
                  f"(baseline={r['baseline_p99_ms']:.0f}ms, {r['ratio']:.2f}x)")
            print(f"    -> blended overall_p99_ms that day: {r['overall_p99_ms']:.0f}ms "
                  f"(a service-wide aggregate can mask a single model's regression)")
        print()

    print("3. QUALITY-PROXY ANOMALIES (regeneration_rate)")
    print("-------------------------------------------------")
    if not quality_anomalies:
        print("  none detected\n")
    else:
        for a in quality_anomalies:
            normal_note = (
                "traditional golden signals were ALL NORMAL this day."
                if a["golden_signals_normal"]
                else "at least one traditional golden signal was also abnormal this day."
            )
            print(f"  {a['date']}: regeneration_rate={a['regeneration_rate']:.3f} "
                  f"(baseline={a['baseline_regeneration_rate']:.3f}, {a['ratio']:.2f}x)")
            print(f"    -> {normal_note}")
        print()

    print("Summary")
    print("-------")
    print(f"Token-cost anomalies:        {len(token_anomalies)}")
    print(f"Per-model latency regressions: {len(latency_regressions)}")
    print(f"Quality-proxy anomalies:     {len(quality_anomalies)}")


def main():
    if len(sys.argv) != 2:
        print("Usage: python ai_observability_anomaly_detector.py <daily_metrics.json>")
        return 1

    data = load_metrics(sys.argv[1])
    days = data["days"]
    baseline_days = data.get("baseline_window_days", DEFAULT_BASELINE_WINDOW_DAYS)

    token_anomalies = detect_token_cost_anomalies(days, baseline_days)
    latency_regressions = detect_model_latency_regressions(days, baseline_days)
    quality_anomalies = detect_quality_proxy_anomalies(days, baseline_days)

    print_report(days, baseline_days, token_anomalies, latency_regressions, quality_anomalies)
    return 0


if __name__ == "__main__":
    sys.exit(main())
