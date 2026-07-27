# Exercise: GPU Cost-Aware Provisioning Estimator

**Session:** 7.5 — Provisioning GPU Clusters & Cost-Aware IaC
**Format:** Self-paced, Python (stdlib only) — no cloud account or Terraform binary needed.

## The idea

This chapter argued that the single biggest lever against runaway GPU
spend isn't a smarter pricing strategy — it's **refusing to provision
anything that isn't tagged for cost attribution**, before it ever costs a
cent, plus choosing spot vs. on-demand vs. reserved deliberately per
workload instead of by habit. This exercise has you build the estimator a
platform team would actually run against a batch of *proposed* GPU node
pools before anyone runs `terraform apply` — computing what each pool
would cost per month, and rejecting any pool that's missing a required
`team`, `project`, or `environment` tag, exactly as a Terraform variable
validation rule would at plan time.

```
For each proposed pool, IN ORDER:

1. Tag check   -- does pool.tags include a non-empty team, project, AND
                   environment? Missing ANY of the three is a REJECT --
                   no partial credit for having two out of three.
2. Cost lookup -- monthly_cost = count * hours_per_month *
                   price_table[instance_type][capacity_type]
3. Workload caution -- (does NOT reject) if tags.workload == "inference"
                   and capacity_type == "spot", flag it: reclaimable
                   capacity is a risky fit for a latency-sensitive
                   serving workload, per this chapter's Part 2.

A pool that fails the tag check is REJECTED regardless of how cheap or
well-shaped it otherwise is. Its cost is still computed so the summary can
show how much spend the tagging policy is actually blocking.
```

## Files

- `price_table.json` — hourly on-demand/spot/reserved rates for three GPU
  instance types (`g4dn.xlarge`, `g5.2xlarge`, `p4d.24xlarge`).
- `proposed_node_pools.json` — 6 proposed node pools: a mix of properly
  tagged and untagged configs, spot/on-demand/reserved capacity, and one
  workload/capacity-type mismatch worth flagging.
- `gpu_cost_estimator.py` — the script you'll complete. Four `TODO`
  functions are left for you to fill in; loading, the report printer, and
  the CLI entry point are done for you.

## Your task

Open `gpu_cost_estimator.py` and complete the four `TODO` functions:

1. `compute_monthly_cost(pool, price_table)` — return `(monthly_cost,
   hourly_rate)`, looking up the rate from `price_table[instance_type]
   [capacity_type]`; raise `ValueError` if either key is missing.
2. `check_required_tags(pool, required_tags)` — return `(ok, missing)` for
   whether `team`, `project`, and `environment` are all present and
   non-empty in `pool["tags"]`.
3. `workload_caution(pool)` — return a caution string (or `None`) for a
   pool tagged `workload: inference` running on `spot` capacity.
4. `estimate_costs(pools, price_table, required_tags)` — process every
   pool in order, tag-check first, compute cost, attach a caution when tags
   pass, and return one result dict per pool.

Once all four are implemented correctly, running:

```
python gpu_cost_estimator.py price_table.json proposed_node_pools.json
```

should print one `APPROVED`/`REJECTED` line per pool (with the missing
tags listed for every rejection, and a caution line for the workload
mismatch), a summary count, and three spend totals.

## Expected output (the real output of the reference solution)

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

## What to look for in your own output

Notice `research-sandbox` — a cheap, on-demand, perfectly reasonably-sized
pool at only $315.60/mo — still gets rejected, purely because it's missing
its `project` tag. Cost has nothing to do with the rejection; the policy
doesn't care whether a pool is expensive or cheap, only whether it can be
attributed to a team, a project, and an environment once the bill arrives.
Also notice `inference-burst-pool` is **approved** despite the caution —
a caution flags a risky design choice, it doesn't block provisioning the
way a missing tag does. And notice the three-line spend summary at the
bottom: `$839.04` of proposed spend is currently being blocked by the
tagging policy alone — that's the real, dollar-denominated size of "the
friction was worth it" for this batch.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-07/session-7.5/`](../../solutions/week-07/session-7.5/)
— run the reference `gpu_cost_estimator.py` against the same
`price_table.json` and `proposed_node_pools.json` and confirm your output
matches line for line.

## Verifying it actually runs

No cloud account or Terraform binary involved anywhere in this exercise —
everything is validated locally:

```
python -m py_compile gpu_cost_estimator.py
python -c "import json; json.load(open('price_table.json'))"
python -c "import json; json.load(open('proposed_node_pools.json'))"
python gpu_cost_estimator.py price_table.json proposed_node_pools.json
```

The first three commands produce no output if the files are syntactically
valid. The fourth should print the full cost report shown above — no
stack traces.

## A note on realism

This simulator captures the two decisions that matter most before
`terraform apply` ever runs: does this proposal carry the tags a real
Terraform variable validation rule would require, and roughly what would
it cost per month given its capacity-type choice. It deliberately leaves
out everything else a real cost-review process layers on top: actual cloud
provider pricing APIs (which change over time and by region), reserved
instance up-front payment amortization, spot price *volatility* (this
tool uses one flat spot rate, but real spot prices fluctuate with demand),
and GPU quota availability itself (Part 1 of the lesson) — a pool can be
perfectly tagged and perfectly costed and still not be provisionable if
the underlying quota was never approved. Treat this as building correct
intuition for the tagging-as-gate and capacity-type-as-cost-lever ideas,
not as a production cost calculator.
