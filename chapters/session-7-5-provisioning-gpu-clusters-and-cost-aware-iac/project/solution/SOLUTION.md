# Solution Walkthrough: Cost-Attribution & Capacity-Type Policy for a Mixed GPU Fleet

Reference solution for the [Session 7.5 project](../index.html). This is a
written-argument deliverable, not an autograded script — compare your own
reasoning and numbers against this, rather than expecting an exact string
match.

---

## Task 1 — Tag audit

Every pool in `current_fleet.json` is checked against `team`, `project`,
`environment`. Five of six pass cleanly. One does not:

**`platform-experiments-fleet`** carries only `{"team": "platform-eng"}` —
missing both `project` and `environment`.

The Terraform variable validation block that should have caught this
(identical to the lesson's Part 4):

```hcl
variable "tags" {
  type = map(string)
  validation {
    condition = alltrue([
      for key in ["team", "project", "environment"] :
      contains(keys(var.tags), key) && length(var.tags[key]) > 0
    ])
    error_message = "tags must include non-empty values for: team, project, environment."
  }
}
```

Under a properly enforced policy, `platform-experiments-fleet`'s original
`terraform apply` would **never have succeeded** — `terraform plan` would
have failed immediately with this validation error, before any AWS API
call was ever made. The fact that this pool exists and has been running
is direct evidence the tagging policy was either never enforced at the
Terraform layer for this pool, or was added to the module after this pool
was already provisioned outside it.

## Task 2 — Workload classification, pool by pool

| Pool | Checkpointed/resumable? | Traffic predictability | Recommendation | Why the other two are wrong |
|---|---|---|---|---|
| `research-pretrain-fleet` | Yes — periodic checkpoints | N/A (batch) | **Spot** | On-demand pays full price for interruption-tolerant work; reserved commits to a fixed footprint for a workload whose size changes run to run. |
| `research-finetune-fleet` | Yes | N/A (batch) | **Spot** | Same reasoning as pretraining — shorter runs, same tolerance. |
| `inference-baseline-fleet` | No | Steady, predictable floor | **Reserved** | Spot risks reclaiming live-serving capacity mid-request; on-demand pays full price for a footprint that never actually shrinks. |
| `inference-burst-fleet` | No | Unpredictable spikes | **On-demand** | Reserved requires committing to a size that doesn't exist for a bursty workload; spot risks reclaiming exactly the capacity meant to absorb a traffic spike, at the worst possible moment. |
| `platform-experiments-fleet` | Yes (ad-hoc batch) | N/A (batch) | **Spot** (once tagged) | Same reasoning as research batch work — but the tagging gap has to be fixed first, since untagged spend can't legitimately be provisioned under this policy at all, regardless of capacity type. |
| `shadow-eval-fleet` | Yes (periodic eval jobs) | N/A (batch) | **Spot** | Small, non-continuous batch jobs — no live traffic depends on them staying up. |

The sharpest point in this table: **`inference-baseline-fleet` and
`inference-burst-fleet` share a `workload: inference` tag but get two
different recommendations** — one reserved, one on-demand, and *neither*
is spot. Conflating "inference" as a single bucket would have missed the
real distinguishing factor: predictability of the traffic itself, not
just the workload category label.

## Task 3 — The policy, stated formally

**Mandatory tags:** `team`, `project`, `environment` — non-empty, enforced
via the Terraform `validation` block in Task 1. No pool is provisionable
without all three, no exceptions carved out for "ad-hoc" or "temporary"
work — `platform-experiments-fleet` is the concrete example of exactly
what happens when an exception is allowed even once.

**Decision framework (a table any engineer can apply without asking):**

| Checkpoint/resume capable? | Traffic pattern | Capacity type |
|---|---|---|
| Yes | N/A (batch/offline) | Spot |
| No | Steady, predictable | Reserved |
| No | Bursty / unpredictable | On-demand |
| No | Not yet characterized | On-demand (default; revisit once traffic pattern is known) |

**Enforcement:** a pool failing the tag check is rejected outright at
`plan` time — full stop, matching the lesson's Part 4 argument that the
friction of an immediate, specific rejection is cheaper than an
unattributed line item discovered on next month's invoice.

## Task 4 — Repricing and the savings estimate

Using `price_table.json` (same rates as the Core exercise) and
`count × hours_per_month × price_table[instance_type][capacity_type]`
per pool:

| Pool | Current (on-demand) | Proposed | Capacity type |
|---|---:|---:|---|
| `research-pretrain-fleet` | $188,770.18 | $64,224.00 | spot |
| `research-finetune-fleet` | $6,060.00 | $2,030.00 | spot |
| `inference-baseline-fleet` | $3,490.56 | $2,093.76 | reserved |
| `inference-burst-fleet` | $1,090.80 | $1,090.80 | on_demand (unchanged) |
| `platform-experiments-fleet` | $526.00 | $157.80 | spot |
| `shadow-eval-fleet` | $757.44 | $227.23 | spot |
| **Total** | **$200,694.98** | **$69,823.59** | |

**Monthly savings: $130,871.38 (65.2%).**

The overwhelming majority of the savings — roughly $124,546 of the
$130,871 total — comes from a single pool, `research-pretrain-fleet`,
purely because it's both the largest node count and the most expensive
instance type in the fleet. This is worth stating explicitly in any real
savings pitch: the case for this policy doesn't rest on six roughly-equal
improvements, it rests overwhelmingly on getting the *one* largest,
most expensive, most fault-tolerant pool onto the right capacity type.
`inference-burst-fleet` is correctly unchanged — its $1,090.80/month cost
is the price of keeping burst serving capacity safe, not a missed saving.

## Task 5 — Risk and monitoring

**What could go wrong moving `research-pretrain-fleet` to spot:** its
8-instance footprint means a single capacity-reclaim event could
interrupt a meaningful fraction of the pretraining run at once if spot
availability for `p4d.24xlarge` tightens in the pool's region — the job
survives via checkpoint/resume, but wall-clock training time becomes less
predictable, and if checkpoint frequency isn't tuned tightly enough,
a poorly-timed reclaim could still cost a non-trivial amount of
uncheckpointed progress. The mitigation is operational, not a reason to
avoid spot: checkpoint frequently enough that a worst-case reclaim only
costs minutes, not hours, of recomputation.

**Why `inference-burst-fleet` correctly stays on full-price on-demand:**
its entire purpose is absorbing unpredictable traffic spikes — the
opposite of the "steady, known footprint" reserved requires, and exactly
the workload profile (live traffic, real SLA) that made spot a bad fit in
the lesson's Part 2. Leaving it on-demand isn't a missed optimization;
it's the one correct choice among three, and treating its unchanged line
item as "unoptimized" would be a real category error.

**Monitoring to catch the next drift:** a scheduled audit (weekly or
per-deploy) that runs this exact Task 1 tag check against every live GPU
resource's actual tags, alerting when any resource is found missing
`team`, `project`, or `environment` — catching drift from resources
provisioned outside the validated module (as `platform-experiments-fleet`
evidently was) rather than relying on the Terraform validation alone,
which only protects resources that go through this specific module in
the first place.
