# Solution: Instrumented-Service Log Analyzer

**Session:** 10.2 — Instrumenting a Service

Reference implementation of all three `TODO` functions from the exercise.
Compare your own attempt against this — the reasoning matters more than
matching line-for-line, but the output for the same `request_log.json`
should match exactly.

## What each function does

- **`emit_structured_logs(requests)`** — walks every request, emitting one
  structured log-line dict per operation (carrying through any extra
  fields the operation has — `cache_hit` for a cache check, `tokens_in` /
  `tokens_out` / `estimated_cost_usd` for an LLM call — without hardcoding
  those field names), then one `request_complete` summary line. Every
  line from a given request shares that request's `request_id`.
- **`compute_golden_signals(requests)`** — traffic is a plain count;
  errors is a count plus a rate; latency is computed as p50/p95/p99 over
  `total_duration_ms`, split into two completely separate buckets for
  successful vs. failed requests (an empty bucket returns `None`s instead
  of crashing on an empty list); saturation is the average and max of
  `queue_depth_at_request` across all requests.
- **`trace_request(logs, request_id)`** — a one-line list comprehension
  filtering `logs` down to the ones matching `request_id`. Deliberately
  almost trivial: that's the chapter's actual argument about what a
  request ID buys you.

## Verified sample output

```
$ python -m py_compile instrument_service.py
$ python instrument_service.py request_log.json
Golden Signals Report
======================
Traffic:     40 requests
Errors:      6 failed (15.0% error rate)
Latency (successful requests): p50=740.6ms  p95=1519.33ms  p99=1669.28ms
Latency (failed requests):     p50=878.99ms  p95=1741.21ms  p99=1741.21ms
Saturation:  avg queue depth=6.0  max queue depth=11

Structured log lines emitted: 139 (across 40 requests)

$ python instrument_service.py request_log.json --trace req-0002

Trace for req-0002
===================
{"cache_hit": false, "duration_ms": 0.37, "event": "operation_complete", "operation": "cache_check", "request_id": "req-0002", "success": true, "timestamp": "2026-08-02T14:03:06Z"}
{"duration_ms": 26.7, "event": "operation_complete", "operation": "db_lookup", "request_id": "req-0002", "success": true, "timestamp": "2026-08-02T14:03:06Z"}
{"duration_ms": 1267.82, "estimated_cost_usd": 0.007449, "event": "operation_complete", "operation": "llm_call", "request_id": "req-0002", "success": false, "timestamp": "2026-08-02T14:03:06Z", "tokens_in": 353, "tokens_out": 426}
{"event": "request_complete", "queue_depth_at_request": 1, "request_id": "req-0002", "success": false, "timestamp": "2026-08-02T14:03:06Z", "total_duration_ms": 1297.3}

$ python instrument_service.py request_log.json --trace req-9999
...
Trace for req-9999
===================
No log lines found for req-9999.
```

## Reading the numbers

- 40 requests, 6 failed → 15.0% error rate — a realistic, noticeable
  amount of failure for an incident-response scenario, not a rounding
  error.
- Successful-request p50 latency (≈741ms) is noticeably *lower* than
  failed-request p50 latency (≈879ms) here — in this fixture, most
  failures are LLM calls that ran nearly to completion before failing,
  not fast-failing rejections. That's exactly why the two buckets are
  tracked separately: a service where failures fail slow needs a
  different fix (e.g., a tighter timeout) than one where they fail fast
  (e.g., a broken input validator).
- Saturation (`queue_depth_at_request`) climbs from 1 up to 11 across
  requests 14–26 in the fixture, then drains back down — a load spike a
  saturation metric would have flagged well before any of the requests in
  that window necessarily failed. Traffic, errors, and latency all
  describe symptoms; saturation is the one that would have paged someone
  *before* those symptoms showed up.
- The `req-0002` trace shows the LLM call carrying `tokens_in`,
  `tokens_out`, and `estimated_cost_usd` right alongside `duration_ms` —
  the concrete version of Sub-topic 4's argument that an LLM span needs
  to capture more than duration, because cost isn't recoverable later from
  duration alone.

## Verifying it actually runs

```
python -m py_compile instrument_service.py
python instrument_service.py request_log.json
python instrument_service.py request_log.json --trace req-0002
python instrument_service.py request_log.json --trace req-9999
```

All four commands were run against this exact `request_log.json` to
produce the output above — nothing here is fabricated.
