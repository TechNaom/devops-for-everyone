# Exercise: Trace Bottleneck Finder

**Session:** 10.1 — The Three Pillars
**Format:** Self-paced, stdlib-only Python — no real tracing backend needed.

## The idea

This chapter's whole point is that metrics, logs, and traces each answer a
different question, and none of them can substitute for another. This
exercise builds the trace half of that story: given `trace.json` — one
request's full journey across multiple services, as a flat list of spans —
reconstruct the call tree, work out how much time each service actually
spent doing its own work (as opposed to just waiting on a downstream
call), and identify the real bottleneck.

The subtle part, on purpose: a span's `duration_ms` includes everything
that happened underneath it, because the parent was "in progress" the
whole time its children were running. That means the longest-duration
span in the raw list is almost always near the root of the tree — not the
actual bottleneck. The real bottleneck is whichever span has the highest
**self time**, and self time is not the same thing as "longest duration"
or "deepest span in the tree." This exercise's own sample data is built so
that all three of those (longest raw duration, deepest span, actual
bottleneck) point at three *different* spans — get the formula wrong and
you'll get a plausible-looking, wrong answer.

## Files

- `trace.json` — one request's spans across 7 services: `api-gateway` (the
  root), `auth-service`, `search-service`, `elastic-proxy`,
  `elastic-cluster`, `shard-lookup`, and `render-service`. Each span has a
  `span_id`, `service`, `start_time_ms`, `duration_ms`, and
  `parent_span_id` (`null` for the root).
- `trace_analyzer.py` — the script you'll complete. It loads `trace.json`,
  builds and prints the call tree, and reports the bottleneck. Three
  `TODO` functions are left for you to fill in; loading, tree printing,
  and the report are done for you.

## Your task

Open `trace_analyzer.py` and complete the three `TODO` functions:

1. `build_call_tree(spans)` — turn the flat list of spans into a dict
   keyed by `span_id`, with a `"children"` list added to each span
   pointing at its direct children's `span_id`s.
2. `compute_self_times(tree)` — for every span, compute
   `self_time_ms = duration_ms - sum(child.duration_ms for child in children)`.
   Read the TODO comment carefully: you subtract each child's own
   `duration_ms`, not the child's self-time.
3. `find_bottleneck(tree, self_times)` — return the `span_id` with the
   highest `self_time_ms`.

Once all three are implemented, running:

```
python trace_analyzer.py trace.json
```

should print the full call tree with self-time annotated at every level,
followed by a bottleneck verdict.

## Sample output (from the reference solution)

```
$ python trace_analyzer.py trace.json
Trace: trace-9f21ac
Total request duration: 1000ms

Call tree (indented by depth, self-time annotated):
=====================================================
api-gateway          duration= 1000ms  self=   40ms  ( 4.0% of total)
  auth-service         duration=   20ms  self=   20ms  ( 2.0% of total)
  search-service       duration=  600ms  self=   50ms  ( 5.0% of total)
    elastic-proxy        duration=  550ms  self=   50ms  ( 5.0% of total)
      elastic-cluster      duration=  500ms  self=  470ms  (47.0% of total)
        shard-lookup         duration=   30ms  self=   30ms  ( 3.0% of total)
  render-service       duration=  340ms  self=  340ms  (34.0% of total)

Bottleneck verdict
===================
Service:    elastic-cluster
Self time:  470ms (47.0% of total request time)
(this is the service that actually consumed the most time doing its own work -- not necessarily the deepest span, and not necessarily the one with the longest raw duration_ms.)
```

Notice what this output proves, concretely:

- The **longest raw `duration_ms`** in the list is `api-gateway`'s
  (1000ms) — but that's the root; its window includes every other span
  nested inside it. It is almost never the useful answer to "what's
  slow," and this script correctly doesn't report it as the bottleneck.
- The **deepest span** in the tree is `shard-lookup` (four levels down)
  — but it's fast (30ms self time, 3% of the request). Depth and slowness
  are unrelated; a deep span can still be fast.
- The **actual bottleneck** is `elastic-cluster` — not the deepest span,
  not the longest-duration span in the raw list, but the one that
  genuinely consumed 47% of the whole request doing its own work (its
  `elastic-proxy` parent and `search-service` grandparent were mostly just
  waiting on it; its own `shard-lookup` child only took 30ms of its
  500ms window).

That's the whole point of a trace: a metric can tell you the request was
slow overall, and a log from any one service can tell you what that
service was doing — but only reconstructing the full call tree and
computing self-time tells you *which* of several services in the chain
was actually responsible.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-10/session-10.1/`](../../solutions/week-10/session-10.1/)
— run the reference `trace_analyzer.py` against the same `trace.json` and
confirm your output matches exactly, line for line.

## Verifying it actually runs

```
python -m py_compile trace_analyzer.py
python trace_analyzer.py trace.json
```

The first command should produce no output (syntactically valid). The
second should print the full call tree and bottleneck verdict above, once
your three `TODO`s are implemented — no stack traces.
