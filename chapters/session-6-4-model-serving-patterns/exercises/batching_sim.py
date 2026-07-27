#!/usr/bin/env python3
"""
Exercise -- Session 6.4: Model Serving Patterns

Request-Batching Simulator (Core-path exercise)

Goal: implement the dynamic-batching algorithm from the chapter -- group a
stream of inference requests into batches within a `max_batch_size` and
`max_queue_delay_ms` window, run them (simulated) through a single
model-serving worker one batch at a time, and compare throughput/latency
across a no-batching baseline, a small-batch config, and a large-batch
config.

No live cluster, no GPU, no real model needed -- this is a pure discrete-
event simulation over a fixed, deterministic list of request arrival times
(see requests.json), validated by just running it with `python`.

Run:
    python batching_sim.py requests.json --config no_batching
    python batching_sim.py requests.json --config small_batch
    python batching_sim.py requests.json --config large_batch
    python batching_sim.py requests.json --config all
"""

import argparse
import copy
import json
import math
import sys

# (max_batch_size, max_queue_delay_ms) for each named scenario.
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
    """TODO (this is the exercise): implement the dynamic-batching algorithm.

    `requests` is a list of dicts, each with at least an "id" and an
    "arrival_time_ms". Requests must be processed in arrival order by a
    SINGLE server (simulating one model-serving worker / one GPU replica)
    that can only work on one batch at a time.

    Requirements:
      1. Sort requests by arrival_time_ms (don't assume the input is
         already sorted).
      2. The server processes batches strictly sequentially -- it cannot
         start collecting the next batch until it has finished processing
         the previous one. Track this with a `server_free_at` time that
         starts at 0.
      3. To form the next batch, starting from the next unbatched request:
         - The batch can't start being "collected" before
           max(server_free_at, that request's arrival_time_ms) --
           call this `window_start`.
         - The batch's deadline is `window_start + max_queue_delay_ms`.
         - Keep adding the next unbatched requests (in arrival order) to
           the batch as long as: the batch has fewer than max_batch_size
           requests in it AND the next request's arrival_time_ms is
           <= the deadline.
         - Stop adding requests as soon as EITHER condition fails --
           either the batch is full, or the next request arrives too late
           to make this batch.
      4. Dispatch time for the finished batch:
         - If the batch reached max_batch_size exactly, dispatch it the
           moment its LAST request arrived (no need to wait for the
           full deadline once the batch is full):
           dispatch_time = max(window_start, last_request_in_batch.arrival_time_ms)
         - Otherwise (the batch is smaller than max_batch_size because no
           more requests arrived in time), dispatch it exactly at the
           deadline: dispatch_time = deadline.
      5. finish_time = dispatch_time + processing_time_ms (the fixed cost
         of running ONE batch through the model, regardless of how many
         requests are in it, up to max_batch_size -- this constant-cost
         assumption is the whole point of batching).
      6. For every request in the batch, record on its dict:
           request["dispatch_time_ms"] = dispatch_time
           request["finish_time_ms"] = finish_time
           request["latency_ms"] = finish_time - request["arrival_time_ms"]
      7. Advance server_free_at = finish_time, and move on to the next
         unbatched request until all requests have been placed into a
         batch.

    Return a list of batches, where each batch is a list of the request
    dicts (now annotated with dispatch_time_ms / finish_time_ms /
    latency_ms) that were grouped together.
    """
    # TODO: implement this whole function.
    raise NotImplementedError("form_batches is not implemented yet")


def compute_metrics(batches):
    """Flatten all processed requests out of `batches` and compute:
    avg_latency_ms, p95_latency_ms, throughput_req_per_sec, avg_batch_size.
    Already implemented -- nothing to change here."""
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
