#!/usr/bin/env python3
"""
Instrumented-Service Log Analyzer -- Session 10.2, Instrumenting a Service.

`request_log.json` simulates 40 requests to a small service. Each request
did between one and three sub-operations (a cache check, a database
lookup, an LLM call) with pre-set simulated durations and success/failure
outcomes -- exactly the kind of data a real instrumented service would
produce if it gave every external call its own span, the way Sub-topic 3
of the lesson argues it should.

Your job is to implement three functions that turn that raw request data
into the three things this chapter is actually about:

  1. emit_structured_logs   -- turn each request into structured (JSON)
                                log lines, every one tagged with the same
                                request_id, instead of ad-hoc free text.
  2. compute_golden_signals -- compute the four golden signals (latency,
                                traffic, errors, saturation) from the
                                simulated request data.
  3. trace_request          -- given a request_id, pull that request's
                                full structured log trail out of the log
                                stream -- the concrete demonstration of why
                                a request_id is what makes correlation
                                possible at all.

Run it:

    python instrument_service.py request_log.json
    python instrument_service.py request_log.json --trace req-0002
"""

import json
import statistics
import sys


def load_requests(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["requests"]


def percentile(values, pct):
    """Nearest-rank percentile over a list of numbers. Given for you."""
    if not values:
        return None
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round((pct / 100) * (len(ordered) - 1))))
    return ordered[k]


# ---------------------------------------------------------------------------
# TODO 1: emit_structured_logs
#
# `requests` is the list of request dicts loaded from request_log.json.
#
# Return a list of structured log-line dicts, built like this, IN ORDER,
# for each request:
#
#   - One dict per operation in request["operations"], each with exactly
#     these fields:
#       {
#         "request_id": request["request_id"],
#         "timestamp": request["timestamp"],
#         "event": "operation_complete",
#         "operation": <the operation's "name">,
#         "duration_ms": <the operation's "duration_ms">,
#         "success": <the operation's "success">,
#       }
#     PLUS: if the operation dict has any extra keys beyond name,
#     duration_ms, and success (e.g. "cache_hit", "tokens_in",
#     "tokens_out", "estimated_cost_usd"), merge those extra keys into
#     the log line too. This is what makes an LLM call's log line carry
#     its token counts and cost, per Sub-topic 4 -- don't hardcode the
#     field names, just carry through whatever extra keys exist.
#
#   - After all of a request's operation log lines, ONE more dict summarizing
#     the whole request:
#       {
#         "request_id": request["request_id"],
#         "timestamp": request["timestamp"],
#         "event": "request_complete",
#         "success": request["success"],
#         "total_duration_ms": request["total_duration_ms"],
#         "queue_depth_at_request": request["queue_depth_at_request"],
#       }
#
# Every single log line -- for every operation, for every request -- must
# carry the SAME request_id as everything else that request did. That's
# the whole point: it's what makes trace_request (TODO 3) possible.
# ---------------------------------------------------------------------------
def emit_structured_logs(requests):
    raise NotImplementedError("TODO 1: implement emit_structured_logs")


# ---------------------------------------------------------------------------
# TODO 2: compute_golden_signals
#
# `requests` is the list of request dicts loaded from request_log.json.
#
# Return a dict with this exact shape:
#
#   {
#     "traffic": {"total_requests": <int>},
#     "errors": {"failed_requests": <int>, "error_rate_pct": <float, 1 decimal>},
#     "latency_ms": {
#       "success": {"p50": <float>, "p95": <float>, "p99": <float>},
#       "failed":  {"p50": <float>, "p95": <float>, "p99": <float>},
#     },
#     "saturation": {"avg_queue_depth": <float, 1 decimal>, "max_queue_depth": <int>},
#   }
#
# Rules:
#   - traffic.total_requests is simply len(requests).
#   - errors.failed_requests counts requests where request["success"] is
#     False. error_rate_pct is (failed / total) * 100, rounded to 1 decimal.
#   - latency_ms.success and latency_ms.failed are each computed from
#     request["total_duration_ms"], but ONLY over requests matching that
#     success/failure outcome -- this is the "track latency for successful
#     and failed requests SEPARATELY" rule from Sub-topic 2. Use the given
#     percentile() helper for p50/p95/p99. If there are zero requests in a
#     bucket (e.g. zero failures), use None for all three percentiles
#     instead of crashing.
#   - saturation.avg_queue_depth is the mean of every request's
#     "queue_depth_at_request", rounded to 1 decimal.
#     saturation.max_queue_depth is the maximum of the same field.
#
# Hint: statistics.mean() handles the averaging; percentile() (given above)
# handles p50/p95/p99 once you've built the right list of durations.
# ---------------------------------------------------------------------------
def compute_golden_signals(requests):
    raise NotImplementedError("TODO 2: implement compute_golden_signals")


# ---------------------------------------------------------------------------
# TODO 3: trace_request
#
# `logs` is the list of structured log-line dicts returned by
# emit_structured_logs (TODO 1). `request_id` is the ID to look up.
#
# Return a list of every log line in `logs` whose "request_id" field
# equals `request_id`, IN THE SAME ORDER they appear in `logs`. Return an
# empty list if no log line matches.
#
# This is deliberately almost trivial to implement -- that's the point.
# The lesson's whole argument about request IDs is that correlation
# should be THIS easy, a single filter over a field every log line
# already carries, instead of guessing from timestamps across millions
# of unstructured lines the way the lesson's "45 minutes" story describes.
# ---------------------------------------------------------------------------
def trace_request(logs, request_id):
    raise NotImplementedError("TODO 3: implement trace_request")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(requests, logs):
    signals = compute_golden_signals(requests)

    print("Golden Signals Report")
    print("======================")
    print(f"Traffic:     {signals['traffic']['total_requests']} requests")
    print(f"Errors:      {signals['errors']['failed_requests']} failed "
          f"({signals['errors']['error_rate_pct']}% error rate)")

    def fmt_bucket(bucket):
        if bucket["p50"] is None:
            return "no requests in this bucket"
        return f"p50={bucket['p50']}ms  p95={bucket['p95']}ms  p99={bucket['p99']}ms"

    print("Latency (successful requests):", fmt_bucket(signals["latency_ms"]["success"]))
    print("Latency (failed requests):    ", fmt_bucket(signals["latency_ms"]["failed"]))
    print(f"Saturation:  avg queue depth={signals['saturation']['avg_queue_depth']}  "
          f"max queue depth={signals['saturation']['max_queue_depth']}")
    print()
    print(f"Structured log lines emitted: {len(logs)} (across {len(requests)} requests)")


def print_trace(logs, request_id):
    trail = trace_request(logs, request_id)
    print(f"\nTrace for {request_id}")
    print("=" * (11 + len(request_id)))
    if not trail:
        print(f"No log lines found for {request_id}.")
        return
    for line in trail:
        print(json.dumps(line, sort_keys=True))


def main():
    if len(sys.argv) < 2:
        print("Usage: python instrument_service.py <request_log.json> [--trace <request_id>]")
        return 1

    requests = load_requests(sys.argv[1])
    logs = emit_structured_logs(requests)

    print_report(requests, logs)

    if len(sys.argv) >= 4 and sys.argv[2] == "--trace":
        print_trace(logs, sys.argv[3])

    return 0


if __name__ == "__main__":
    sys.exit(main())
