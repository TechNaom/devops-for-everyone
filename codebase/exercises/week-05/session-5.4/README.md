# Exercise: Simplified Scheduler Simulator

**Session:** 5.4 — Scheduling AI Workloads
**Format:** Self-paced, stdlib-only Python — no real cluster needed.

## The idea

The Kubernetes scheduler's placement decision, underneath all its scoring
and affinity machinery, starts with a hard filter: which nodes even have
enough *unclaimed* CPU, memory, and GPU capacity to fit a given Pod at all.
This exercise has you build a simplified version of exactly that filter —
"first-fit" placement against a small simulated cluster (a JSON file of
nodes and Pods) — so you can run it, test it, and see the "no fractional
GPU" rule from the chapter play out concretely, without needing a real
Kubernetes cluster or any GPUs.

The rule you're implementing matches the one described in the chapter:

```
- A node "fits" a Pod only if it has enough free cpu AND memory_gi AND gpu,
  simultaneously, right now.

- GPUs are whole, indivisible units: a Pod requesting gpu: 1 needs a node
  with >= 1 FULL free GPU of its own. There is no combining leftover GPU
  fractions from two different nodes to satisfy one Pod's request -- this
  matches how the real Kubernetes scheduler treats nvidia.com/gpu as an
  extended, non-fractional resource by default.

- Pods are scheduled in order, first-fit: the first pod in the list gets
  first pick of capacity; whatever it consumes is gone for every pod
  considered after it.

- A Pod that doesn't fit on ANY node stays Pending -- it is not an error.
```

## Files

- `cluster_data.json` — a simulated cluster: 4 nodes (2 CPU-only, 2 with
  GPUs) and 8 Pods (a mix of ordinary CPU/memory workloads and
  GPU-requesting training/inference jobs).
- `scheduler_sim.py` — the script you'll complete. It loads the JSON,
  applies first-fit placement, and prints a scheduled/pending report for
  every Pod. Four `TODO` functions are left for you to fill in; data
  loading, the report printer, and the CLI entry point are done for you.

## Your task

Open `scheduler_sim.py` and complete the four `TODO` functions:

1. `node_has_capacity(node, pod)` — return `True` if a node currently has
   enough free `cpu`, `memory_gi`, **and** `gpu` to fit the pod, all three
   simultaneously.
2. `allocate(node, pod)` — mutate a node's remaining capacity in place once
   a pod has been scheduled onto it (subtract the pod's cpu/memory/gpu from
   the node's available amounts).
3. `find_node_for_pod(nodes, pod)` — return the first node (in list order)
   for which `node_has_capacity` is `True`, or `None` if no node fits.
4. `schedule_pods(nodes, pods)` — process every pod in order, find it a
   node, allocate its resources if one is found (so later pods see reduced
   capacity), or record it as unschedulable (`None`) if not. Return the
   full list of `(pod, node_name_or_None)` results.

Once all four are implemented correctly, running:

```
python scheduler_sim.py cluster_data.json
```

should print a `SCHEDULED`/`PENDING` line for every Pod in
`cluster_data.json`, plus a summary count and the original cluster
capacity.

## What to look for in your own output

`cluster_data.json` is deliberately built so that **two Pods end up
Pending, specifically because of GPU exhaustion, not CPU or memory** —
`big-inference` (requesting 2 GPUs) and `greedy-gpu-job` (requesting 1 GPU)
both arrive after every available GPU across the two GPU nodes has already
been claimed by the three `finetune-job-*` Pods ahead of them in the list.
Once you've got your implementation working, look at your own output and
confirm you can explain, in your own words, exactly why those two Pods
specifically are the ones left Pending, while every other Pod including
plenty with real (non-GPU) resource demands schedules successfully.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-05/session-5.4/`](../../solutions/week-05/session-5.4/)
— run the reference `scheduler_sim.py` against the same `cluster_data.json`
and confirm your output matches line for line.

## Verifying it actually runs

```
python -m py_compile scheduler_sim.py
python scheduler_sim.py cluster_data.json
```

If the first command produces no output, the file is syntactically valid.
The second should print one line per Pod plus a summary — no stack traces.

## A note on realism

This simulator captures the placement *logic* correctly — the filter step
every real scheduler decision starts with, and the specific, whole-unit
way GPUs are handled differently from CPU/memory. It deliberately leaves
out everything the real Kubernetes scheduler adds on top of that filter:
scoring plugins, node affinity/anti-affinity, taints and tolerations,
priority and preemption, and the actual device-plugin machinery that wires
a physical GPU into a container. Treat this as a way to build correct
intuition for the filter step, not as a claim that this is the whole
scheduler.
