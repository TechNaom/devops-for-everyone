# Project README: Drift-Detection & Alerting Policy for a Shared GPU Cluster

## Files

- `scenario.md` — the shared-GPU-cluster setup and the specific problem
  this project asks you to reason through. Read this first.
- `gpu_cluster_declared.json` / `gpu_cluster_observed.json` — the
  declared/observed pair for this project's scenario (two tenants,
  `vision` and `nlp`, sharing one cluster).
- `drift_detector.py` — the Core exercise's reference solution, copied
  here so you can run it directly against this project's own data:
  `python drift_detector.py gpu_cluster_declared.json gpu_cluster_observed.json`.
- `policy-worksheet.md` — the file you complete: classify each of this
  scenario's 7 findings into a response tier, then generalize into rules
  that would hold for findings you haven't seen yet.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
Infrastructure Drift Report
===========================

+ ADDED (1)
  [DANGEROUS] bucket-shared-scratch (storage_bucket) -- untracked resource, no entry in declared_infra.json; missing required tags: team, cost-center

~ MODIFIED (6)
  [COSMETIC ] alarm-shared-gpu-utilization (monitoring_alarm)
      threshold: declared=90  observed=75
  [DANGEROUS] bucket-nlp-checkpoints (storage_bucket)
      tags.cost-center: declared='cc-1002'  observed=None
  [COSMETIC ] bucket-vision-checkpoints (storage_bucket)
      description: declared='Vision team model checkpoints, private'  observed='Vision checkpoints (private)'
  [COSMETIC ] gpu-pool-nlp-h100 (gpu_node_pool)
      spot: declared=False  observed=True
  [COSMETIC ] gpu-quota-us-east-h100 (gpu_quota_request)
      requested_count: declared=8  observed=16
  [DANGEROUS] sg-nlp-serving (security_group)
      ingress_ports: declared=[443, 8443]  observed=[443, 8443, 22]

(unchanged: 2 resource(s))
---------------------------
Total findings: 7  |  Dangerous: 3  |  Cosmetic: 4
```

The whole point of this project: three of those `COSMETIC`-tagged
findings (`spot` flipping, quota doubling, an alarm threshold changing)
are **not** all equally harmless, and the Core exercise's classifier has
no rule at all covering GPU quota or spot/capacity fields — it defaults
them to `COSMETIC` purely because none of its four hard-coded rules
match. Designing the policy that fixes that gap, in writing, is the task.

## How to work through it

1. Run `drift_detector.py` yourself against the two JSON files and read
   every finding.
2. Read `scenario.md` in full.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — both the
   per-finding table (Part 1) and the general rules (Parts 2–3).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile drift_detector.py
python drift_detector.py gpu_cluster_declared.json gpu_cluster_observed.json
python -c "import json; json.load(open('gpu_cluster_declared.json')); json.load(open('gpu_cluster_observed.json'))"
```
