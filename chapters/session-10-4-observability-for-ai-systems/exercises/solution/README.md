# Solution: AI Observability Anomaly Detector

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `detect_token_cost_anomalies(days, baseline_days)` | A list of flagged days | Baseline average of `avg_tokens_per_request` over the first `baseline_days` entries; flags any later day exceeding `baseline * TOKEN_COST_TOLERANCE` (1.5x). Each flagged day also carries `golden_signals_normal`, computed by checking error rate, overall p99 latency, and request count against their own baselines. |
| `detect_model_latency_regressions(days, baseline_days)` | A list of flagged (day, model) pairs | Computes a SEPARATE baseline p99 per model name (not one blended baseline), then flags any later day/model pair exceeding `baseline_for_that_model * LATENCY_TOLERANCE` (1.6x). Carries that day's blended `overall_p99_ms` alongside it so the report can show whether the aggregate metric reflected the regression. |
| `detect_quality_proxy_anomalies(days, baseline_days)` | A list of flagged days | Same shape as the token-cost function, applied to `regeneration_rate` with `QUALITY_PROXY_TOLERANCE` (2.0x). |

## Sample input / output

Given this repo's `daily_metrics.json` — 14 days for a fictional
customer-support LLM service, `support-copilot`, routing between a small
fast model (`support-fast`) and a large frontier model
(`support-frontier`):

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

## Why each result comes out the way it does

- **Per-model latency regression, 7/24–7/25 — caught, and the aggregate
  would have hidden it.** `support-frontier`'s p99 jumps from a ~1795ms
  baseline to 4320–4460ms — a real regression, likely an infra or capacity
  issue specific to the larger model. But `support-frontier` is a minority
  of total traffic, so the blended `overall_p99_ms` only moves from ~610ms
  to ~660–670ms — a ~8% wobble nobody would page on. A dashboard that only
  ever shows one blended latency number for the whole service would have
  missed this regression completely; only a per-model breakdown catches it.
- **Token-cost anomaly, 7/27 onward — caught, and it never recovers on its
  own.** `avg_tokens_per_request` jumps from a ~450 baseline to ~1300–1360
  and stays there for the rest of the window. Every one of those seven days
  reports `golden_signals_normal: True` — error rate, overall latency, and
  traffic all stay within normal range the entire time. This is the
  lesson's worked scenario made concrete: a prompt-template bug (or similar)
  that roughly triples token usage is a real, ongoing cost incident that
  is completely invisible to every traditional golden signal, every single
  day it continues.
- **Quality-proxy anomaly, 7/30 — caught, and it's a second, independent
  problem on top of the first.** `regeneration_rate` spikes to 0.115
  against a 0.041 baseline (2.84x) while the token-cost anomaly is still
  ongoing — two unrelated AI-specific problems stacked on the same day,
  neither one visible to error rate, latency, or traffic, and neither one
  explaining the other. This is exactly why a mature setup tracks all three
  signal categories independently rather than assuming one elevated metric
  explains everything else that looks off.

## Verifying this script and its data

```
python -m py_compile ai_observability_anomaly_detector.py
python ai_observability_anomaly_detector.py daily_metrics.json
```

Both commands were run against this solution to produce the output above
verbatim.
