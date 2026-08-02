# Solution: Trace Bottleneck Finder

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `build_call_tree(spans)` | A dict `span_id -> span dict (+ "children")` | Two passes: first copy every span into the dict with an empty `"children"` list, then walk the spans again and append each span's `span_id` onto its parent's `"children"` list, using `parent_span_id`. |
| `compute_self_times(tree)` | A dict `span_id -> self_time_ms` | For each span, `self_time_ms = duration_ms - sum(tree[child]["duration_ms"] for child in children)`. No recursion needed — the formula only ever looks at a span's own `duration_ms` and its *direct* children's `duration_ms`, which are already known values sitting in `tree`. |
| `find_bottleneck(tree, self_times)` | The `span_id` with the highest `self_time_ms` | `max(self_times, key=lambda span_id: self_times[span_id])` — one line, because `self_times` already holds the exact number that defines "bottleneck." |

## Sample input / output

Given this repo's `trace.json` (7 spans across 7 services, one request),
the full run:

```
$ python -m py_compile trace_analyzer.py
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

Both commands were run against this solution to produce the output above
verbatim.

## Why the self-time numbers come out the way they do

Walk the tree bottom-up to sanity-check the arithmetic:

- **`shard-lookup`** has no children: `self_time = 30 - 0 = 30`.
- **`elastic-cluster`**'s only child is `shard-lookup` (`duration_ms: 30`):
  `self_time = 500 - 30 = 470`. This is the number that matters — 470ms
  is `elastic-cluster` genuinely doing its own work (querying its own
  index, presumably), completely separate from the 30ms it spent waiting
  on `shard-lookup`.
- **`elastic-proxy`**'s only child is `elastic-cluster`
  (`duration_ms: 500`): `self_time = 550 - 500 = 50`. Almost all of
  `elastic-proxy`'s window was spent waiting on `elastic-cluster` — it
  only did 50ms of its own work (presumably marshaling the request and
  response).
- **`search-service`**'s only child is `elastic-proxy`
  (`duration_ms: 550`): `self_time = 600 - 550 = 50`. Same pattern one
  level up — `search-service` is mostly a pass-through to
  `elastic-proxy` for this request.
- **`auth-service`** and **`render-service`** have no children, so their
  self-time equals their full `duration_ms` (20ms and 340ms).
- **`api-gateway`** (the root) has three children — `auth-service` (20),
  `search-service` (600), `render-service` (340), summing to 960:
  `self_time = 1000 - 960 = 40`. `api-gateway` itself only did 40ms of
  work (presumably routing) across the whole 1000ms request.

Sanity check: every span's self-time should sum to the root's total
duration, since the tree fully nests with no gaps: `40 + 20 + 50 + 50 +
470 + 30 + 340 = 1000`. That matches `api-gateway`'s `duration_ms` of
1000 exactly — a useful check to run against your own implementation if
your numbers don't match this README's.

## Why this is the whole point of the exercise

Three different, wrong-but-plausible answers a rushed implementation
might produce, and why each is wrong:

- **"The bottleneck is `api-gateway` — it has the longest `duration_ms`
  in the raw list (1000ms)."** Wrong: `api-gateway`'s duration includes
  every other span nested inside it. The root (or any span near the root)
  will almost always have the largest raw duration in the list, precisely
  *because* it's an aggregate of everything under it — that's not useful
  information about where the time actually went.
- **"The bottleneck is `shard-lookup` — it's the deepest span in the
  tree, so it must be where things got slow."** Wrong: depth and slowness
  are unrelated. `shard-lookup` is four levels down and only accounts for
  30ms — a tiny fraction of the request. A request can go arbitrarily
  deep through fast services.
- **"Subtract each child's self-time from the parent, not the child's
  full duration."** Wrong, and the subtlest mistake: a parent's window is
  occupied by a child for exactly as long as the child's own
  `duration_ms` reports — regardless of what that child did internally
  (waited on its own children, or did its own work). Subtracting a
  child's self-time instead of its full duration would double-count time
  the child's own descendants consumed, inflating the parent's apparent
  self-time.

`elastic-cluster` is the correct bottleneck precisely because it's the
one span where the gap between "how long its window was" (500ms) and
"how long its own child's window was" (30ms) is largest — 470ms of real,
unaccounted-for work happening inside that one service, which is exactly
the kind of thing a metric dashboard (which only sees a request as one
number) and a single service's own logs (which show detail but not the
cross-service chain) both structurally cannot surface on their own. Only
the full trace makes it visible.

## Verifying this script and its data

```
python -m py_compile trace_analyzer.py
python trace_analyzer.py trace.json
python -c "import json; json.load(open('trace.json'))"
```

All three commands were run against this solution with no errors.
