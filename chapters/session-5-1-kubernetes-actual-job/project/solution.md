# Project Solution: The Node That Went Dark

Reference implementation: [`node_reconcile_solution.py`](node_reconcile_solution.py).
Read this after a genuine attempt at `node_reconcile_starter.py`.

## The reasoning, step by step

**1. A node failure isn't a Pod failure — treat it as one anyway, deliberately.**
`split_pods_by_node_health()` doesn't ask "is this specific Pod broken?" It
asks "is the node this Pod is standing on healthy?" That's the whole point
of this project: `webapp-c3` and `webapp-d4` never individually reported a
crash — they were evicted purely because the ground under them
disappeared. This mirrors the real node controller from the chapter's
worked scenario exactly: once a node is marked `NotReady`, everything
scheduled on it is treated as no longer trustworthy, regardless of what
each individual Pod was actually doing at the moment the node went dark.

```python
def split_pods_by_node_health(pods, nodes):
    still_running = []
    evicted = []
    for pod in pods:
        if nodes.get(pod["node"]) == "healthy":
            still_running.append(pod)
        else:
            evicted.append(pod)
    return still_running, evicted
```

**2. The gap calculation is identical to the Core exercise — that's the point.**
`needed = desired_replicas - len(still_running)` is exactly the same
diffing logic from the Core exercise's `reconcile()`. Adding node-awareness
didn't require a different reconciliation *concept* — it required a
richer definition of "actual state" (Pods on healthy nodes only) feeding
into the same subtraction. This is the chapter's Part 4 argument made
concrete in code: the mechanism doesn't change; only the shape of the gap
does.

**3. Placement has to recompute load after every single placement, not just once.**
A subtle bug this project is designed to catch: if you compute "the
least-loaded node" once and then place *all* replacements there, you can
stack every replacement onto a single node instead of spreading them —
exactly the naive mistake a real scheduler avoids. The reference solution
rebuilds `working_set` and recomputes load inside the loop, one placement
at a time:

```python
working_set = list(still_running)
for _ in range(max(needed, 0)):
    target_node = pick_least_loaded_node(candidates, working_set)
    new_pod = {"id": generate_pod_id(), "node": target_node}
    placed.append(new_pod)
    working_set.append(new_pod)
```

Trace it against the scenario: after eviction, `node-1` has 2 Pods
(`webapp-a1`, `webapp-b2`) and `node-3` has 1 (`webapp-e5`) — `node-2` is
excluded from candidates entirely because it's down. The first
replacement goes to `node-3` (load 1, the lowest). After that placement,
`node-3`'s load becomes 2, tying `node-1` — the tiebreak picks
alphabetically, so the second replacement goes to `node-1`. Never once
does a replacement get placed on `node-2`, because it was excluded from
`candidate_nodes` from the start, not filtered out after the fact.

**4. `node-2` is excluded from candidates, not filtered after scheduling.**
`healthy_nodes(nodes)` builds the candidate list *before* any placement
decision happens, which matters: it's structurally impossible for this
implementation to ever suggest scheduling a replacement onto a down node,
because that node was never in the set of options being chosen from —
mirroring how a real scheduler's node-filtering step works (Part 3 of the
lesson), rather than "try to schedule anywhere, then notice it failed and
retry."

## Full reference output

```
Before failure: all nodes healthy, desired state matches actual state.

*** node-2 has gone dark (heartbeat missed, marked NotReady) ***

Node failure detected. Reconciliation plan:
  - EVICT webapp-c3 (was on node-2, now unreachable)
  - EVICT webapp-d4 (was on node-2, now unreachable)
  + PLACE webapp-lfxct on node-3
  + PLACE webapp-ncsbp on node-1
```

(Your own generated Pod IDs will differ — `random.seed(7)` in the
reference only pins the IDs shown above to make this walkthrough
reproducible; the node placement pattern — `node-3` then `node-1`, never
`node-2` — is what actually matters and should match regardless of seed.)

## A note on why this is a simulation, not a tested cluster manifest

Everything in this project runs against in-memory Python dicts and lists
— there's no live Kubernetes cluster available in this environment to
validate this against `kubectl`. The value here is entirely in the
reasoning: correctly partitioning actual state by node health, keeping the
gap calculation identical to the flat-count case, and getting placement
right (recomputed load, structurally excluded down nodes) are the same
judgment calls a real scheduler and a real node controller make — just
expressed here in code you can read, run, and modify directly instead of
observing as a black box.

## Extending it further (optional)

If you want to push this past what the project asks for: try adding a
second simultaneous node failure and confirm placement still spreads
correctly across whatever's left, or add a maximum-Pods-per-node cap and
handle the case where there isn't enough healthy capacity left to place
every replacement — which is exactly the real-world condition a cluster
autoscaler (Week 6) exists to react to.
