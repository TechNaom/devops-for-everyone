# Exercise: Build an AI Observability Anomaly Detector

**Session:** 10.4 — Observability for AI Systems
**Format:** Self-paced, stdlib-only Python — no real observability stack needed.

## The idea

This chapter's whole point is that traditional golden signals — error rate,
overall latency, traffic — are necessary but not sufficient for an
AI-serving system. A prompt-template bug can triple token cost, one model
behind a multi-model gateway can regress hard while the blended latency
number stays calm, and users can start rejecting answers at a much higher
rate than usual — and every one of those can happen while error rate stays
near zero, overall latency looks normal, and request volume doesn't move at
all. This exercise has you build a small anomaly detector that watches for
exactly those three AI-specific signals, given a 14-day time series of daily
aggregates (`daily_metrics.json`) for a fictional customer-support LLM
service, `support-copilot`.

## Files

- `daily_metrics.json` — 14 days of daily aggregates: request count, error
  rate, overall latency percentiles, **per-model** latency percentiles
  (`support-fast` and `support-frontier`), total/average tokens per
  request, and a proxy quality signal (`regeneration_rate`, the fraction of
  responses users immediately asked the model to regenerate). The first 4
  days (`baseline_window_days`) are the "known good" baseline window.
- `ai_observability_anomaly_detector.py` — the script you'll complete.
  Three `TODO` functions are left for you to fill in; loading, baseline
  averaging helpers, and report printing are done for you.

## Your task

Open `ai_observability_anomaly_detector.py` and complete the three `TODO`
functions:

1. `detect_token_cost_anomalies(days, baseline_days)` — flag any day (after
   the baseline window) where `avg_tokens_per_request` exceeds the baseline
   average by more than `TOKEN_COST_TOLERANCE`, and record whether the
   traditional golden signals (error rate, overall p99 latency, request
   count) were all normal that same day.
2. `detect_model_latency_regressions(days, baseline_days)` — for each model
   that appears in `latency_by_model`, compute its own baseline p99 and flag
   any day where that specific model's p99 exceeds it by more than
   `LATENCY_TOLERANCE` — alongside that day's blended `overall_p99_ms`, so
   you can see whether the aggregate number reflected the regression.
3. `detect_quality_proxy_anomalies(days, baseline_days)` — same shape as
   function 1, but for `regeneration_rate` and `QUALITY_PROXY_TOLERANCE`.

Once all three are implemented, running:

```
python ai_observability_anomaly_detector.py daily_metrics.json
```

should print a full three-section report.

## Sample output (from the reference solution)

Verified by actually running the reference solution against
`daily_metrics.json`:

```
$ python ai_observability_anomaly_detector.py daily_metrics.json
AI Observability Anomaly Report
================================
Days analyzed: 14  (baseline window: first 4 days)

1. TOKEN-COST ANOMALIES
------------------------
  2026-07-27: avg_tokens_per_request=1320 (baseline=450, 2.93x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.
  2026-07-28: avg_tokens_per_request=1340 (baseline=450, 2.98x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.
  2026-07-29: avg_tokens_per_request=1310 (baseline=450, 2.91x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.
  2026-07-30: avg_tokens_per_request=1330 (baseline=450, 2.96x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.
  2026-07-31: avg_tokens_per_request=1350 (baseline=450, 3.00x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.
  2026-08-01: avg_tokens_per_request=1300 (baseline=450, 2.89x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.
  2026-08-02: avg_tokens_per_request=1360 (baseline=450, 3.02x)
    -> traditional golden signals (error rate, overall latency, traffic) were ALL NORMAL this day -- this anomaly would have been invisible to a standard dashboard.

2. PER-MODEL LATENCY REGRESSIONS
----------------------------------
  2026-07-24: model=support-frontier  p99=4320ms (baseline=1795ms, 2.41x)
    -> blended overall_p99_ms that day: 660ms (a service-wide aggregate can mask a single model's regression)
  2026-07-25: model=support-frontier  p99=4460ms (baseline=1795ms, 2.48x)
    -> blended overall_p99_ms that day: 670ms (a service-wide aggregate can mask a single model's regression)

3. QUALITY-PROXY ANOMALIES (regeneration_rate)
-------------------------------------------------
  2026-07-30: regeneration_rate=0.115 (baseline=0.041, 2.84x)
    -> traditional golden signals were ALL NORMAL this day.

Summary
-------
Token-cost anomalies:        7
Per-model latency regressions: 2
Quality-proxy anomalies:     1
```

Read the story in the data: on **7/24–7/25**, `support-frontier`'s p99
latency more than doubles (an infra regression on that specific model) while
the blended `overall_p99_ms` barely moves — `support-fast` carries most of
the traffic, so the aggregate hides exactly what a per-model breakdown
catches. Starting **7/27**, `avg_tokens_per_request` almost triples and
never recovers for the rest of the window — a silent cost regression that
every traditional golden signal misses completely, every single day. On
**7/30**, `regeneration_rate` spikes on top of the still-elevated token
cost — two independent problems on the same day, neither visible to error
rate, latency, or traffic.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-10/session-10.4/`](../../solutions/week-10/session-10.4/)
— run the reference script against the same file and confirm your output
matches.

## Verifying it actually runs

```
python -m py_compile ai_observability_anomaly_detector.py
python ai_observability_anomaly_detector.py daily_metrics.json
```

The first command confirms your script is syntactically valid. The second
should print the full three-section report once your three `TODO`s are
implemented — no stack traces.
