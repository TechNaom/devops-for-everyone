# Solution: GPU Cost-Aware Provisioning Estimator

**Session:** 7.5 — Provisioning GPU Clusters & Cost-Aware IaC

Reference solution for the [exercise](../../../exercises/week-07/session-7.5/).
All four `TODO` functions are implemented: `compute_monthly_cost`,
`check_required_tags`, `workload_caution`, and `estimate_costs`.

## Run it

```
python gpu_cost_estimator.py price_table.json proposed_node_pools.json
```

## Output

```
GPU Cost-Aware Provisioning Estimator
========================================================================
  [APPROVED] research-finetune-a100   p4d.24xlarge  x2   spot       $8920.00/mo
  [APPROVED] inference-llm-serving    g5.2xlarge    x6   on_demand  $5235.84/mo
  [APPROVED] inference-burst-pool     g5.2xlarge    x2   spot       $584.64/mo
             -> caution: spot capacity for a latency-sensitive "inference" workload is a risky mismatch (see lesson Part 2)
  [REJECTED] research-sandbox         g4dn.xlarge   x3   on_demand  $315.60/mo
             -> missing required cost-attribution tag(s): project
  [REJECTED] shadow-experiment-pool   g5.2xlarge    x1   reserved   $523.44/mo
             -> missing required cost-attribution tag(s): team, project, environment
  [APPROVED] finetune-reserved-pool   p4d.24xlarge  x1   reserved   $14155.20/mo
------------------------------------------------------------------------
  Total pools: 6  |  Approved: 4  |  Rejected (untagged): 2

  Approved monthly spend (would actually be provisioned): $28895.68
  Flagged monthly spend (blocked by tagging policy):       $839.04
  Combined monthly spend if tagging were NOT enforced:     $29734.72
```

See the exercise [README.md](../../../exercises/week-07/session-7.5/README.md)
for the full task write-up, what to look for in the output, and how this
simulator's realism is deliberately bounded.
