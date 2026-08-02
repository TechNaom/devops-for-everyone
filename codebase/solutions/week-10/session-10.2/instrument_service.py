#!/usr/bin/env python3
"""
Instrumented-Service Log Analyzer -- Session 10.2, Instrumenting a Service
-- reference solution.

Turns raw simulated request data (request_log.json) into structured log
lines, the four golden signals, and a request-ID-based trace lookup.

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
    """Nearest-rank percentile over a list of numbers."""
    if not values:
        return None
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round((pct / 100) * (len(ordered) - 1))))
    return ordered[k]


def emit_structured_logs(requests):
    logs = []
    core_op_fields = {"name", "duration_ms", "success"}

    for request in requests:
        for op in request["operations"]:
            line = {
                "request_id": request["request_id"],
                "timestamp": request["timestamp"],
                "event": "operation_complete",
                "operation": op["name"],
                "duration_ms": op["duration_ms"],
                "success": op["success"],
            }
            extra_fields = {k: v for k, v in op.items() if k not in core_op_fields}
            line.update(extra_fields)
            logs.append(line)

        logs.append({
            "request_id": request["request_id"],
            "timestamp": request["timestamp"],
            "event": "request_complete",
            "success": request["success"],
            "total_duration_ms": request["total_duration_ms"],
            "queue_depth_at_request": request["queue_depth_at_request"],
        })

    return logs


def _latency_bucket(durations):
    if not durations:
        return {"p50": None, "p95": None, "p99": None}
    return {
        "p50": percentile(durations, 50),
        "p95": percentile(durations, 95),
        "p99": percentile(durations, 99),
    }


def compute_golden_signals(requests):
    total = len(requests)
    failed = [r for r in requests if not r["success"]]
    succeeded = [r for r in requests if r["success"]]

    error_rate_pct = round((len(failed) / total) * 100, 1) if total else 0.0

    success_durations = [r["total_duration_ms"] for r in succeeded]
    failed_durations = [r["total_duration_ms"] for r in failed]

    queue_depths = [r["queue_depth_at_request"] for r in requests]

    return {
        "traffic": {"total_requests": total},
        "errors": {"failed_requests": len(failed), "error_rate_pct": error_rate_pct},
        "latency_ms": {
            "success": _latency_bucket(success_durations),
            "failed": _latency_bucket(failed_durations),
        },
        "saturation": {
            "avg_queue_depth": round(float(statistics.mean(queue_depths)), 1) if queue_depths else 0.0,
            "max_queue_depth": max(queue_depths) if queue_depths else 0,
        },
    }


def trace_request(logs, request_id):
    return [line for line in logs if line["request_id"] == request_id]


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
