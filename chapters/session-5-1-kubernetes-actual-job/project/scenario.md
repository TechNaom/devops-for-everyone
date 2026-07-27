# Project Scenario: The Node That Went Dark

The Core-path exercise for this session simulated the simplest possible
reconciliation loop: a flat desired replica count against a flat list of
running Pods, with no notion of *where* those Pods actually live. Real
clusters aren't that simple — Pods run on specific nodes, and nodes fail
independently of the Pods running on them. This project adds that missing
piece back in.

## The setup

A small simulated cluster has three worker nodes: `node-1`, `node-2`, and
`node-3`, each currently reporting healthy. A Deployment declares
**5 replicas** of `webapp` should be running. The scheduler placed them
across the cluster like this:

| Pod | Node |
|---|---|
| `webapp-a1` | `node-1` |
| `webapp-b2` | `node-1` |
| `webapp-c3` | `node-2` |
| `webapp-d4` | `node-2` |
| `webapp-e5` | `node-3` |

Desired state (5 replicas) matches actual state (5 Pods, all on healthy
nodes) — the reconciliation loop is quiet.

## The failure

`node-2` goes dark — a hardware fault, exactly like the chapter's worked
scenario. It stops reporting a heartbeat, and after its grace period
expires, the node controller marks it `NotReady`. `webapp-c3` and
`webapp-d4`, both scheduled on `node-2`, can no longer be trusted to be
running or reporting correctly — a real cluster treats Pods on a
`NotReady` node as no longer part of actual state, exactly as Part 5 of
the lesson (the worked node-failure scenario) describes.

## Your job

Extend the Core exercise's reconciliation logic to be **node-aware**:

1. **Detect the failure.** Given a cluster state (a mapping of node name
   to health) and a Pod-to-node assignment, figure out which Pods are no
   longer actually counted as running, because the node they're on is
   down — not because the Pod itself was individually reported as
   crashed.
2. **Evict.** Those Pods should be reported as evicted/removed from
   actual state — they're not coming back on a dead node.
3. **Reschedule, onto *healthy* nodes only.** Compute how many
   replacement Pods are needed to get back to the desired replica count,
   and assign each replacement to one of the *remaining healthy* nodes —
   never back onto the node that's down. Use a simple least-loaded
   placement: always place a new Pod on whichever healthy node currently
   has the fewest Pods assigned to it (breaking ties by node name), which
   is a simplified stand-in for the real scheduler's job of spreading
   load rather than stacking everything on one box.
4. **Print the plan**, clearly separating evictions from new placements,
   so the output tells the same story a real `kubectl get events` would:
   what got evicted, and where each replacement landed.

## What makes this the Pro-path version

The Core exercise's reconciliation only ever had one axis to reason about
(a count). This version adds a second axis — *placement* — and a
failure that isn't "a Pod individually crashed" but "the ground a group of
Pods was standing on disappeared out from under all of them at once."
Reasoning correctly about *which* Pods are affected (only the ones on the
down node, not all 5) and *where* replacements should land (spread across
what's left, never back on the dead node) is exactly the kind of judgment
call a real scheduler — and an architect reasoning about node failure
domains, availability zones, and anti-affinity — has to get right.

## What you're given

- `node_reconcile_starter.py` — starter script with the cluster state
  above already wired up, and `TODO`s marking exactly what to implement.
- `solution.md` — the full reference implementation and reasoning, once
  you've made a genuine attempt.
