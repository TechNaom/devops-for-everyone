# Reference Solution: `instrument_ai_service.py`

**Session 10.6 — Week 10 Lab: Mini Build Day**

Fully implemented, run and verified. This is the worked reference for the exercise in
[`codebase/exercises/week-10/session-10.6/`](../../../exercises/week-10/session-10.6/).

## What this is

One small, end-to-end simulation of Week 10's whole concept chain, in one runnable tool:

- **`service_request_log.json`** — a simulated structured log of 20 requests (10.2) to a small AI
  service, split across two models: `support-copilot` (a straightforward FAQ-style assistant) and
  `rag-research-agent` (a slower, multi-step retrieval-augmented model). Each entry carries
  `latency_ms`, `input_tokens`/`output_tokens`, `cost_usd`, `queue_depth_at_arrival` (a saturation
  proxy), `success` (bool), and `quality_ok` (bool — a quality-proxy signal captured independently
  of whether the request technically succeeded, the way 10.4 argues an AI service's instrumentation
  has to).
- **`slo_config.json`** — this service's first SLO: `availability_target: 0.99` and
  `quality_target: 0.95`.
- **`instrument_ai_service.py`** — computes the four golden signals (`compute_golden_signals`), a
  per-model breakdown of latency percentiles, token/cost totals, and quality rate
  (`compute_model_breakdown`), and error-budget consumption against the SLO for *both* the
  availability SLI and the quality SLI (`compute_error_budget`) — then writes the full computed
  report to `observability_report.json`.

No real observability backend, no real Prometheus/Grafana/OpenTelemetry stack, no real LLM API
anywhere — everything here is stdlib-only Python reasoning over two JSON files, the same
constraint every other exercise in this repo runs under.

## Running it

```
python instrument_ai_service.py service_request_log.json slo_config.json
```

This writes the full computed report to `observability_report.json` by default (pass
`--report-out` to choose a different destination).

## Verified output

Actually run against this solution; output below is real, not hand-written.

```
python instrument_ai_service.py service_request_log.json slo_config.json
```

```
AI Service Observability Report
================================

Golden signals:
  Traffic: 20 requests
  Latency (success, avg): 768.5 ms
  Latency (failed, avg):  n/a (no failed requests)
  Error rate: 0.0%
  Saturation (avg queue depth at arrival): 3.10

Per-model breakdown:
  support-copilot (10 requests)
    latency p50=205ms p95=230ms
    tokens: 1155 in / 573 out
    cost: $0.0183
    quality_ok rate: 90.0%
  rag-research-agent (10 requests)
    latency p50=1300ms p95=1600ms
    tokens: 9920 in / 2430 out
    cost: $0.1206
    quality_ok rate: 50.0%

Error budget vs. SLO:
  [availability] target=99.0% actual=100.0%
    allowed_failures=0.20  actual_failures=0
    budget consumed: 0.0%  status=OK
  [quality] target=95.0% actual=70.0%
    allowed_failures=1.00  actual_failures=6
    budget consumed: 600.0%  status=OVER BUDGET

Wrote full report to observability_report.json
```

### The result this dataset is built to demonstrate

- **Every single request in this batch technically "succeeded."** Zero timeouts, zero errors,
  zero exceptions — `error_rate` is `0.0%`, and the availability SLI comes in at a perfect `100%`
  against a `99%` target, consuming `0%` of its error budget. On a dashboard that only tracks
  availability, this service looks completely healthy.
- **The quality SLI tells a very different story.** Only `70%` of responses passed the
  quality-proxy check (a downstream faithfulness/relevance check standing in for what 10.4 argues
  a real AI service needs), against a `95%` target — `600%` of the quality error budget consumed,
  six full quality failures against an allowed budget of just one. This is the whole point of the
  exercise: a service can be perfectly "up" and still be badly failing the thing users actually
  came for, and only a quality-aware SLO — built the way 10.3's error-budget math and 10.4's
  quality-signal argument together require — would ever surface that.
- **The per-model breakdown is what makes the quality problem legible, not just visible.**
  `support-copilot` is fine on its own (`90%` quality rate). `rag-research-agent` is not
  (`50%`) — its multi-step retrieval process is measurably slower (`p50=1300ms` vs. `205ms`,
  `p95=1600ms` vs. `230ms`) and more expensive per request (`$0.1206` total vs. `$0.0183` total
  across the same 10-request sample), *and* it's the model actually driving the blended `70%`
  quality number down. A report that only printed one fleet-wide quality number (`70%`) would tell
  an on-call engineer something is wrong without telling them *what to actually go fix* — this is
  10.1's aggregation-hides-detail point, made concrete: the per-model breakdown is what turns "the
  quality SLI is over budget" into "go look at `rag-research-agent` specifically."

`observability_report.json` (written by this run):

```json
{
  "golden_signals": {
    "traffic_total": 20,
    "latency_success_avg_ms": 768.5,
    "latency_failed_avg_ms": null,
    "error_rate": 0.0,
    "saturation_avg_queue_depth": 3.1
  },
  "model_breakdown": {
    "support-copilot": {
      "request_count": 10,
      "latency_p50_ms": 205,
      "latency_p95_ms": 230,
      "total_input_tokens": 1155,
      "total_output_tokens": 573,
      "total_cost_usd": 0.0183,
      "quality_ok_rate": 0.9
    },
    "rag-research-agent": {
      "request_count": 10,
      "latency_p50_ms": 1300,
      "latency_p95_ms": 1600,
      "total_input_tokens": 9920,
      "total_output_tokens": 2430,
      "total_cost_usd": 0.1206,
      "quality_ok_rate": 0.5
    }
  },
  "error_budget": {
    "availability": {
      "target": 0.99,
      "actual": 1.0,
      "total_requests": 20,
      "allowed_failures": 0.20000000000000018,
      "actual_failures": 0,
      "budget_consumed_pct": 0.0,
      "status": "OK"
    },
    "quality": {
      "target": 0.95,
      "actual": 0.7,
      "total_requests": 20,
      "allowed_failures": 1.0000000000000009,
      "actual_failures": 6,
      "budget_consumed_pct": 599.9999999999994,
      "status": "OVER BUDGET"
    }
  }
}
```

(`allowed_failures` and `budget_consumed_pct` for the quality SLI print as `1.00` and `600.0%` in
the human-readable report above — the tiny `...0009` / `...9994` tails visible in the raw JSON are
ordinary floating-point arithmetic, not a bug, and don't change the `OVER BUDGET` verdict.)

## Design notes (why it's built this way)

- **Successful and failed latency are two separate numbers, never one blended average**
  (`compute_golden_signals`) — 10.2's golden-signals argument, applied directly. This dataset
  happens to have zero failed requests, which is exactly why `latency_failed_avg_ms` has to return
  `None` instead of crashing on a division by zero or silently defaulting to `0` (a `0` there would
  misleadingly read as "failures are instant," when the true answer is "there are no failures to
  measure at all").
- **The per-model breakdown groups every metric by `model` before computing anything** —
  latency percentiles, token/cost totals, and quality rate are all computed *within* each model's
  own requests, never blended across the fleet first. This is 10.1's aggregation-hides-detail point
  made concrete: a single `70%` quality number across the whole service completely hides that one
  model is fine and the other is failing badly.
- **The error budget is computed identically for both SLIs, via one shared helper
  (`_budget_for_sli`)** — the same formula, applied to two different failure definitions. This is
  deliberate: a quality-based SLI isn't a softer, secondary check bolted onto a "real" availability
  SLI — 10.4's argument is that it's an equally real, equally budget-consuming signal, and the code
  treats it that way structurally, not just in a comment.
- **`allowed_failures` is guarded against division by zero.** At small sample sizes and high
  targets, `total_requests * (1 - target)` can land at or near zero — a target of `1.0` (100%,
  zero tolerance) makes it exactly zero. The guard returns `0.0%` consumed if there were also zero
  actual failures (a genuinely perfect result), or `inf`% if there were any failures at all against
  a zero-tolerance budget, rather than crashing the whole report.

## Checking your work

If you're comparing this against your own filled-in `codebase/exercises/week-10/session-10.6/`
attempt: run the script against the provided files and confirm your output matches this file's,
number-for-number.
