# Exercise — Session 6.4: Model Serving Patterns

## Request-Batching Simulator

**Goal:** Implement the dynamic-batching algorithm from the chapter — the same mechanism Triton (and any dynamic-batching-capable model server) uses to group concurrent inference requests into batches that make efficient use of a GPU, instead of running each request through the model one at a time.

### Requirements — no cluster, no GPU needed

There is no live cluster or GPU wired up for this exercise, and none is needed. This is a pure, deterministic discrete-event simulation over a fixed list of request arrival times (`requests.json`) — validated by simply running it with `python`, the same constraint noted throughout this program's Kubernetes-adjacent exercises. Nothing here talks to a network, a real model, or real infrastructure.

### Instructions

1. Open `batching_sim.py`.
2. Fill in the one TODO: `form_batches(requests, max_batch_size, max_queue_delay_ms, processing_time_ms)`. The full algorithm is spelled out step-by-step in the function's docstring — in short:
   - Process requests in arrival order through a single server that handles one batch at a time.
   - Close a batch the instant it reaches `max_batch_size`, **or** the instant the oldest request currently in it has waited the full `max_queue_delay_ms` — whichever happens first.
   - Every request in a batch shares the same `dispatch_time_ms` and `finish_time_ms`; `processing_time_ms` is a fixed per-batch cost regardless of how many requests are in it (up to `max_batch_size`) — that fixed cost is the entire reason batching improves throughput.
3. Run it against the three built-in scenarios:
   ```
   python batching_sim.py requests.json --config no_batching
   python batching_sim.py requests.json --config small_batch
   python batching_sim.py requests.json --config large_batch
   python batching_sim.py requests.json --config all
   ```

### The dataset

`requests.json` contains 18 requests with a deliberately bursty arrival pattern: a tight burst of 10 requests inside a 14ms window (simulating a real traffic spike), then a slower trickle of 7 more spaced roughly 15–25ms apart, then one isolated request arriving alone, long after everything else has finished. `processing_time_ms` (50ms) is the fixed cost of running one batch — of any size up to `max_batch_size` — through the (simulated) model.

### The three configs to compare

- `no_batching` — `max_batch_size=1`, `max_queue_delay_ms=0`. Every request processed alone, immediately, one after another. The latency/throughput baseline.
- `small_batch` — `max_batch_size=4`, `max_queue_delay_ms=10`.
- `large_batch` — `max_batch_size=8`, `max_queue_delay_ms=30`.

### What "done well" looks like

For each config, your simulator should print: total requests, total batches, average batch size, average latency, p95 latency, wall-clock duration, and throughput (req/sec). Compare all three reports and answer, in your own words, before checking the solution:

1. Which config has the best (lowest) average latency, and why?
2. Which config has the best (highest) throughput, and why?
3. Is a bigger `max_queue_delay_ms` always better for throughput? Look closely at what actually happens in `large_batch` versus `small_batch` on this specific dataset before answering — the honest answer here is more interesting than "bigger window = better."

### Debug the Reasoning

A teammate proposes: "let's just set `max_queue_delay_ms` to something huge, like 500ms — that way we always get the biggest possible batches and the best possible GPU efficiency." What's wrong with that reasoning, and what would you actually observe in the simulator's p95 latency number if you tried it against this dataset (especially for request #18, which arrives alone at `t=260ms` with nothing else nearby)?

<details>
<summary>Click to reveal a model answer</summary>

A single, isolated request — like request #18 in this dataset, which arrives at t=260ms with no other request anywhere nearby — gets no batching benefit at all from a larger `max_queue_delay_ms`; there's nothing to batch it with. What a huge window actually does to that request is force it to sit and wait the *entire* window before being dispatched alone anyway, since nothing arrives to fill the batch — directly inflating its latency for zero throughput gain. A large `max_queue_delay_ms` only pays off when traffic is genuinely bursty enough that more requests reliably arrive within the window to fill up a batch; against sparse or evenly-spaced traffic, it's pure added latency with no offsetting benefit. Tuning this knob has to be based on the real traffic pattern, not just "bigger number, better efficiency."

</details>

## Solution

See `codebase/solutions/week-06/session-6.4/` for a complete, runnable reference implementation, including the real output from running it against this exact `requests.json`.
