#!/usr/bin/env python3
"""
AI Observability Anomaly Detector -- Session 10.4, Observability for AI Systems.

Takes `daily_metrics.json` -- a day-by-day time series of aggregates for an
LLM-backed service (request count, error rate, overall latency percentiles,
PER-MODEL latency percentiles, total/average tokens, and a proxy quality
signal, regeneration_rate) -- and flags three kinds of anomaly that ordinary
golden-signal dashboards (error rate, overall latency, traffic) can miss
entirely:

  1. A token-cost anomaly: avg_tokens_per_request jumps well beyond baseline,
     even on a day where error rate and overall latency look completely
     normal -- the exact "invisible to traditional signals" failure this
     chapter's worked scenario describes (a prompt-template bug that
     re-sends full conversation history on every turn).

  2. A per-model latency regression: one specific model's p99 latency
     degrades, which an aggregate/blended service-level p99 can hide if
     that model isn't the majority of traffic.

  3. A quality-proxy anomaly: regeneration_rate spikes -- an imperfect but
     useful signal that users are rejecting answers and asking again.

No real observability stack is required -- everything runs against one
local JSON file with stdlib-only Python. You'll need Python 3 installed;
nothing else.

Run it:

    python ai_observability_anomaly_detector.py daily_metrics.json
"""

import json
import sys

# How many of the leading days in the file form the "known good" baseline
# window that every later day gets compared against. Overridden by the
# file's own "baseline_window_days" field if present.
DEFAULT_BASELINE_WINDOW_DAYS = 4

# A day's avg_tokens_per_request more than this multiple of the baseline
# average counts as a token-cost anomaly.
TOKEN_COST_TOLERANCE = 1.5

# A day's model p99 latency more than this multiple of that SAME MODEL's
# baseline p99 counts as a per-model latency regression.
LATENCY_TOLERANCE = 1.6

# A day's regeneration_rate more than this multiple of the baseline average
# counts as a quality-proxy anomaly.
QUALITY_PROXY_TOLERANCE = 2.0

# A day's error_rate / overall_p99_ms / request_count within this multiple
# of the baseline average is considered "normal" -- used to explicitly call
# out cases where the traditional golden signals looked fine despite a real
# problem elsewhere.
GOLDEN_SIGNAL_NORMAL_TOLERANCE = 1.25


def load_metrics(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def average(values):
    return sum(values) / len(values)


# ---------------------------------------------------------------------------
# TODO 1: detect_token_cost_anomalies
#
# `days` is the list of per-day dicts from daily_metrics.json, in date
# order. `baseline_days` is how many leading days form the baseline window.
#
# Compute the baseline average of avg_tokens_per_request over the FIRST
# `baseline_days` entries of `days`. Then, for every day in `days` AFTER
# the baseline window, flag it as a token-cost anomaly if:
#
#     day["avg_tokens_per_request"] > baseline_avg_tokens * TOKEN_COST_TOLERANCE
#
# Return a list of dicts, one per flagged day, each with:
#   "date"                  -- the day's date string
#   "avg_tokens_per_request"-- that day's value
#   "baseline_avg_tokens"   -- the baseline value it was compared against
#   "ratio"                 -- avg_tokens_per_request / baseline_avg_tokens
#   "golden_signals_normal" -- True if error_rate, overall_p99_ms, and
#                               request_count were ALL within
#                               GOLDEN_SIGNAL_NORMAL_TOLERANCE of their own
#                               baseline averages that same day (compute
#                               those three baselines the same way, over the
#                               same baseline window)
#
# Hint: write a small local helper that checks "is `value` within
# `tolerance`x of `baseline`" -- you'll want the same check for error_rate,
# overall_p99_ms, and request_count.
# ---------------------------------------------------------------------------
def detect_token_cost_anomalies(days, baseline_days):
    raise NotImplementedError("TODO 1: implement detect_token_cost_anomalies")


# ---------------------------------------------------------------------------
# TODO 2: detect_model_latency_regressions
#
# `days` is the same list as above. `baseline_days` is the baseline window
# size.
#
# For EACH model name that appears in latency_by_model (collect the set of
# model names across all days), compute that model's baseline average p99
# latency over the first `baseline_days` entries (skip a day for a given
# model if that model isn't present in that day's latency_by_model).
#
# Then, for every day AFTER the baseline window, and for every model present
# in that day's latency_by_model, flag it as a latency regression if:
#
#     day_p99_for_model > baseline_p99_for_that_model * LATENCY_TOLERANCE
#
# Return a list of dicts, one per flagged (day, model) pair, each with:
#   "date"            -- the day's date string
#   "model"           -- the model name
#   "p99_ms"          -- that day's p99 for that model
#   "baseline_p99_ms" -- the baseline p99 for that model
#   "ratio"           -- p99_ms / baseline_p99_ms
#   "overall_p99_ms"  -- that day's BLENDED overall_p99_ms, so the report can
#                        show whether the aggregate metric reflected the
#                        regression or hid it
#
# Hint: build the per-model baseline dict first (model name -> baseline p99),
# then loop days x models.
# ---------------------------------------------------------------------------
def detect_model_latency_regressions(days, baseline_days):
    raise NotImplementedError("TODO 2: implement detect_model_latency_regressions")


# ---------------------------------------------------------------------------
# TODO 3: detect_quality_proxy_anomalies
#
# Same shape as TODO 1, but for `regeneration_rate` instead of
# `avg_tokens_per_request`, using QUALITY_PROXY_TOLERANCE instead of
# TOKEN_COST_TOLERANCE.
#
# Return a list of dicts, one per flagged day, each with:
#   "date"                  -- the day's date string
#   "regeneration_rate"     -- that day's value
#   "baseline_regeneration_rate" -- the baseline value
#   "ratio"                 -- regeneration_rate / baseline_regeneration_rate
#   "golden_signals_normal" -- same three-signal check as TODO 1
# ---------------------------------------------------------------------------
def detect_quality_proxy_anomalies(days, baseline_days):
    raise NotImplementedError("TODO 3: implement detect_quality_proxy_anomalies")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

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
