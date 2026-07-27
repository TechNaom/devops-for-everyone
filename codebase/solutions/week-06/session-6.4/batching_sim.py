#!/usr/bin/env python3
"""
Request-Batching Simulator -- Session 6.4, Model Serving Patterns.
Reference solution.

See the exercise scaffold at
codebase/exercises/week-06/session-6.4/batching_sim.py for the full
docstring explaining what this simulates and why.

Run it:

    python batching_sim.py requests.json --config all
"""

import argparse
import copy
import json
import math
import sys

CONFIGS = {
    "no_batching": {"max_batch_size": 1, "max_queue_delay_ms": 0},
    "small_batch": {"max_batch_size": 4, "max_queue_delay_ms": 10},
    "large_batch": {"max_batch_size": 8, "max_queue_delay_ms": 30},
}


def load_requests(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    requests = [dict(r) for r in data["requests"]]
    processing_time_ms = data["processing_time_ms"]
    return requests, processing_time_ms


def form_batches(requests, max_batch_size, max_queue_delay_ms, processing_time_ms):
    """
    Discrete-event dynamic-batching simulation.

    A single server processes batches strictly sequentially. To form each
    batch: start collecting no earlier than max(server_free_at, next
    request's arrival); a batch closes the instant it reaches
    max_batch_size, or the instant the oldest request in it has waited
    max_queue_delay_ms -- whichever happens first.
    """
    reqs = sorted(requests, key=lambda r: r["arrival_time_ms"])
    n = len(reqs)
    batches = []
    i = 0
    server_free_at = 0.0

    while i < n:
        window_start = max(server_free_at, reqs[i]["arrival_time_ms"])
        deadline = window_start + max_queue_delay_ms

        j = i
        while j < n and (j - i) < max_batch_size and reqs[j]["arrival_time_ms"] <= deadline:
            j += 1

        batch = reqs[i:j]

        if len(batch) == max_batch_size:
            # Batch filled up -- no reason to wait for the deadline.
            dispatch_time = max(window_start, batch[-1]["arrival_time_ms"])
        else:
            # Ran out the clock waiting for more requests that never came
            # (in time); dispatch whatever's here right at the deadline.
            dispatch_time = deadline

        finish_time = dispatch_time + processing_time_ms
        for r in batch:
            r["dispatch_time_ms"] = dispatch_time
            r["finish_time_ms"] = finish_time
            r["latency_ms"] = finish_time - r["arrival_time_ms"]

        batches.append(batch)
        server_free_at = finish_time
        i = j

    return batches


def compute_metrics(batches):
    all_requests = [r for batch in batches for r in batch]
    n = len(all_requests)

    latencies = sorted(r["latency_ms"] for r in all_requests)
    avg_latency = sum(latencies) / n
    p95_index = min(n - 1, math.ceil(0.95 * n) - 1)
    p95_latency = latencies[p95_index]

    first_arrival = min(r["arrival_time_ms"] for r in all_requests)
    last_finish = max(r["finish_time_ms"] for r in all_requests)
    wall_clock_ms = last_finish - first_arrival
    throughput = (n / wall_clock_ms) * 1000 if wall_clock_ms > 0 else float("inf")

    avg_batch_size = n / len(batches)

    return {
        "total_requests": n,
        "total_batches": len(batches),
        "avg_batch_size": avg_batch_size,
        "avg_latency_ms": avg_latency,
        "p95_latency_ms": p95_latency,
        "wall_clock_ms": wall_clock_ms,
        "throughput_req_per_sec": throughput,
    }


def print_report(name, config, metrics):
    print(f"--- {name}  (max_batch_size={config['max_batch_size']}, "
          f"max_queue_delay_ms={config['max_queue_delay_ms']}) ---")
    print(f"  total requests:       {metrics['total_requests']}")
    print(f"  total batches:        {metrics['total_batches']}")
    print(f"  avg batch size:       {metrics['avg_batch_size']:.2f}")
    print(f"  avg latency:          {metrics['avg_latency_ms']:.1f} ms")
    print(f"  p95 latency:          {metrics['p95_latency_ms']:.1f} ms")
    print(f"  wall-clock duration:  {metrics['wall_clock_ms']:.1f} ms")
    print(f"  throughput:           {metrics['throughput_req_per_sec']:.2f} req/sec")
    print()


def run_config(requests, processing_time_ms, name, config):
    reqs_copy = copy.deepcopy(requests)
    batches = form_batches(
        reqs_copy,
        config["max_batch_size"],
        config["max_queue_delay_ms"],
        processing_time_ms,
    )
    metrics = compute_metrics(batches)
    print_report(name, config, metrics)
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Request-batching simulator")
    parser.add_argument("requests_file", help="Path to a requests.json file")
    parser.add_argument(
        "--config",
        default="all",
        choices=list(CONFIGS.keys()) + ["all"],
        help="Which scenario to run (default: all)",
    )
    args = parser.parse_args()

    requests, processing_time_ms = load_requests(args.requests_file)
    print(f"Loaded {len(requests)} requests, processing_time_ms={processing_time_ms}\n")

    names = list(CONFIGS.keys()) if args.config == "all" else [args.config]
    for name in names:
        run_config(requests, processing_time_ms, name, CONFIGS[name])


if __name__ == "__main__":
    sys.exit(main())
