# Exercise: Instrumented-Service Log Analyzer

**Session:** 10.2 — Instrumenting a Service
**Format:** Self-paced, stdlib-only Python — no real service, tracing backend, or LLM API key needed.

## The idea

This chapter's whole point is that "add metrics, logs, and traces" is
definitions, not practice — the real work is deciding which fields go in a
log line, which numbers deserve a dashboard, and which operations deserve
their own span. This exercise hands you `request_log.json`, a fixture
simulating 40 requests to a small service — each one doing some mix of a
cache check, a database lookup, and an LLM call, with pre-set simulated
durations, success/failure outcomes, and (for LLM calls) token counts and
cost. Your job is to turn that raw data into the three concrete things
this chapter is about: structured logs tagged with a consistent
`request_id`, the four golden signals, and a request-ID-based correlation
lookup.

## Files

- `request_log.json` — 40 simulated requests. Each has a `request_id`,
  `timestamp`, `success`, `queue_depth_at_request` (the saturation proxy),
  `handler_self_time_ms`, `total_duration_ms`, and a list of `operations`
  (each with a `name`, `duration_ms`, `success`, and — for `llm_call`
  operations — `tokens_in`, `tokens_out`, `estimated_cost_usd`).
- `instrument_service.py` — the script you'll complete. It loads the
  fixture, prints a golden-signals report, and (optionally) traces one
  request. Three `TODO` functions are left for you; loading, percentile
  math, and report printing are done for you.

## Your task

Open `instrument_service.py` and complete the three `TODO` functions:

1. `emit_structured_logs(requests)` — turn each request into structured
   (JSON-shaped) log-line dicts: one per operation, plus one summarizing
   the whole request. Every log line for a given request must carry that
   request's `request_id` — that consistency is the entire point of
   Sub-topic 1.
2. `compute_golden_signals(requests)` — compute traffic (request count),
   errors (failed count and rate), latency (p50/p95/p99, computed
   **separately** for successful and failed requests, per Sub-topic 2),
   and saturation (average and max queue depth) from the raw request data.
3. `trace_request(logs, request_id)` — given the log lines from
   `emit_structured_logs` and a target `request_id`, return every log line
   that belongs to that request, in order. This is deliberately close to
   trivial — that's the argument the lesson makes: correlation should be
   this easy once every log line carries a request ID.

Once all three are implemented, running:

```
python instrument_service.py request_log.json
python instrument_service.py request_log.json --trace req-0002
```

should print a full golden-signals report, and — with `--trace` — the
complete structured log trail for one specific request.

## Sample output (from the reference solution)

```
$ python instrument_service.py request_log.json
Golden Signals Report
======================
Traffic:     40 requests
Errors:      6 failed (15.0% error rate)
Latency (successful requests): p50=740.6ms  p95=1519.33ms  p99=1669.28ms
Latency (failed requests):     p50=878.99ms  p95=1741.21ms  p99=1741.21ms
Saturation:  avg queue depth=6.0  max queue depth=11

Structured log lines emitted: 139 (across 40 requests)
```

Notice failed-request latency (p50 ≈ 879ms) is tracked completely
separately from successful-request latency (p50 ≈ 741ms) — exactly
Sub-topic 2's rule. And the saturation numbers show a real load pattern:
queue depth stays near 1 for the first dozen requests, climbs to 11
mid-window, and drains back down by the end — a saturation signal that
would have been climbing well before any of these requests actually
failed.

Tracing a specific failing request shows exactly what request-ID
correlation buys you:

```
$ python instrument_service.py request_log.json --trace req-0002

Trace for req-0002
===================
{"cache_hit": false, "duration_ms": 0.37, "event": "operation_complete", "operation": "cache_check", "request_id": "req-0002", "success": true, "timestamp": "2026-08-02T14:03:06Z"}
{"duration_ms": 26.7, "event": "operation_complete", "operation": "db_lookup", "request_id": "req-0002", "success": true, "timestamp": "2026-08-02T14:03:06Z"}
{"duration_ms": 1267.82, "estimated_cost_usd": 0.007449, "event": "operation_complete", "operation": "llm_call", "request_id": "req-0002", "success": false, "timestamp": "2026-08-02T14:03:06Z", "tokens_in": 353, "tokens_out": 426}
{"event": "request_complete", "queue_depth_at_request": 1, "request_id": "req-0002", "success": false, "timestamp": "2026-08-02T14:03:06Z", "total_duration_ms": 1297.3}
```

One filter over one field (`request_id`), and the entire story of what
`req-0002` did is right there in order: cache miss, a fast DB lookup, then
an LLM call that took 1.27 seconds *and failed*, carrying its own token
counts and cost — this is exactly the per-call span data Sub-topic 4
argues an LLM call needs that a generic external-call log line wouldn't
capture. Compare this against the lesson's "45 minutes vs. under 5
minutes" story: this is what "under 5 minutes" actually looks like as a
command.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-10/session-10.2/`](../../solutions/week-10/session-10.2/)
— run the reference `instrument_service.py` against the same
`request_log.json` and confirm your output matches exactly (down to the
percentile values).

## Verifying it actually runs

```
python -m py_compile instrument_service.py
python instrument_service.py request_log.json
python instrument_service.py request_log.json --trace req-0002
python instrument_service.py request_log.json --trace req-9999
```

The first command should produce no output (syntactically valid). The
next two should print a full report (and a trace) once your three
`TODO`s are implemented — no stack traces. The last one (a request ID
that doesn't exist) should print `No log lines found for req-9999.`
instead of crashing — a quick check that `trace_request` handles a
no-match case cleanly.
