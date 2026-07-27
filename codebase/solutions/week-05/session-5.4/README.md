# Solution: Simplified Scheduler Simulator

Reference implementation for [`codebase/exercises/week-05/session-5.4/`](../../../exercises/week-05/session-5.4/).

## Run it

```
python scheduler_sim.py cluster_data.json
```

## What the four completed functions do

- `node_has_capacity(node, pod)` — `node["cpu"] >= pod["cpu"] and
  node["memory_gi"] >= pod["memory_gi"] and node["gpu"] >= pod["gpu"]`, all
  three simultaneously. Because gpu counts are whole numbers, this single
  comparison already enforces the "no fractional GPU" rule.
- `allocate(node, pod)` — subtracts the pod's cpu/memory_gi/gpu from the
  node's remaining capacity, in place.
- `find_node_for_pod(nodes, pod)` — returns the first node in list order
  for which `node_has_capacity` is `True`, else `None`.
- `schedule_pods(nodes, pods)` — loops over pods in order, calling
  `find_node_for_pod`, then `allocate` on a hit (so later pods see reduced
  capacity), recording `(pod, node_name)` or `(pod, None)` for a miss.

## Expected output against the sample data

Against `cluster_data.json` (4 nodes: two CPU-only, two with 1 and 2 GPUs;
8 pods processed in file order):

- `web-api`, `batch-etl`, and `tiny-worker` (no GPU requested) — **SCHEDULED**
  onto `cpu-node-a`, which has more than enough spare CPU/memory for all
  three combined.
- `finetune-job-1` (1 GPU) — **SCHEDULED** onto `gpu-node-a`, the only node
  with a free GPU at that point (`gpu-node-a` has exactly 1).
- `finetune-job-2` and `finetune-job-3` (1 GPU each) — **SCHEDULED**, both
  onto `gpu-node-b` (which started with 2 GPUs) — one for each job, leaving
  `gpu-node-b` at 0 free GPUs afterward.
- `big-inference` (requesting 2 GPUs) — **PENDING**. By the time it's
  considered, every GPU node has 0 GPUs free: `gpu-node-a` gave its 1 GPU
  to `finetune-job-1`, and `gpu-node-b` gave both of its 2 GPUs to
  `finetune-job-2` and `finetune-job-3`. No node has 2 whole GPUs free, and
  there's no mechanism to combine leftover GPU capacity across two nodes to
  satisfy one Pod — exactly the "no fractional GPU" constraint from the
  chapter.
- `greedy-gpu-job` (1 GPU) — **PENDING** for the same reason: both GPU
  nodes are already fully claimed by the time it's considered, even though
  both nodes still have plenty of free CPU and memory. This is the clearest
  illustration in the dataset that GPU scarcity, not CPU/memory scarcity,
  is what's blocking these two Pods.

Totals: 8 Pods, 6 scheduled, 2 pending.

## Verified

```
python -m py_compile scheduler_sim.py   # no output = syntactically valid
python scheduler_sim.py cluster_data.json   # prints full report, no traceback
```

Actually run and confirmed against this exact `cluster_data.json` — output
reproduced above is the real output of this script, not a hypothetical.
