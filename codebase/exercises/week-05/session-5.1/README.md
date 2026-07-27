# Exercise: Build a Reconciliation Loop Simulator

**Session 5.1 — Kubernetes' Actual Job (Core path)**

## The task

This chapter's whole point is that Kubernetes doesn't run containers by
executing a one-time script — it continuously reconciles a *desired state*
(how many replicas should exist) against an *actual state* (what's really
running), and takes action to close any gap it finds. There's no live
cluster in this environment, and you don't need one to feel how that
mechanism actually works: you're going to write the reconciliation logic
itself, in plain Python, against two lists.

You'll write a function that takes:

- `desired_replicas` — an integer, e.g. `5`
- `actual_pods` — a list of currently-running simulated Pod IDs, e.g.
  `["pod-a1", "pod-b2", "pod-c3"]`

...and computes the **diff**, printing exactly what a real controller would
do about it:

- If there are **fewer** actual Pods than desired, print that N new Pods
  need to be **started**, and generate IDs for them.
- If there are **more** actual Pods than desired, print that N existing
  Pods need to be **stopped**, and say which ones.
- If actual already matches desired, print that no action is needed —
  this is the normal, boring case a real controller spends most of its
  time in.

This is a genuine simplification of what the Deployment/ReplicaSet
controller in a real cluster does on every reconciliation pass (Part 2 and
Part 4 of the chapter walk through the real version in detail) — you're
not simulating scheduling, node placement, or health checks here, just the
core diffing-and-acting logic that everything else is built on top of.

## Files

- `reconcile.py` — starter script with the overall structure in place and
  `TODO`s marking exactly what you need to fill in.
- `../../solutions/week-05/session-5.1/reconcile.py` — full reference
  implementation, once you've made a genuine attempt.

## Running it

```bash
python reconcile.py
```

The script runs three built-in scenarios (scale-up, scale-down, and a
simulated crash where actual state has silently dropped) and prints the
reconciliation actions for each, so you can see the same logic handle three
different real-world triggers described in Part 4 of the chapter.

## TODOs in `reconcile.py`

1. `reconcile(desired_replicas, actual_pods)` — compute the gap between
   `len(actual_pods)` and `desired_replicas` and return a plan describing
   what to start/stop. This is the heart of the exercise.
2. `generate_pod_id()` — produce a plausible new Pod ID for anything the
   plan says to start (any short, unique-looking string is fine — a real
   cluster would generate something like `webapp-7f9d4c9c5b-x2j4p`).
3. `print_plan(plan)` — print the plan in a readable way, matching the
   format shown in the expected output below.

## Expected output shape (scale-up scenario)

```
=== Scenario: scale-up (desired=5, actual=3) ===
Desired replicas: 5
Actual pods:      ['webapp-a1', 'webapp-b2', 'webapp-c3']
Gap detected: 2 short of desired state.
Reconciliation actions:
  + START webapp-<new-id-1>
  + START webapp-<new-id-2>
```

Your exact generated IDs won't match this literally — that's fine. What
matters is: correct count of start/stop actions, and no action printed at
all when desired already equals actual.

## A note on "no cluster needed"

This script is a deliberate simplification that runs anywhere Python runs
— it's not a stand-in for `kubectl`, and it doesn't talk to any real
scheduler or container runtime. The goal is to make the *reconciliation
concept itself* — observe, compare, act, repeat — concrete enough that you
can watch it work with your own eyes, before you meet the real Kubernetes
objects that implement it in Session 5.2.

## Checking your work

There's no automated grader for this exercise. Run your script against the
three built-in scenarios, confirm the start/stop counts match what you'd
expect by hand, then compare your approach against
`../../solutions/week-05/session-5.1/reconcile.py`.
