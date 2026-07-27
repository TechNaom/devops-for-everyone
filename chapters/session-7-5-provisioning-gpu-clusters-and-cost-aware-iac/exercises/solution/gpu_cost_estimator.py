#!/usr/bin/env python3
"""
GPU Cost-Aware Provisioning Estimator -- Session 7.5, Provisioning GPU
Clusters & Cost-Aware IaC.

Estimates the monthly cost of a batch of PROPOSED GPU node-pool configs
(instance type, count, spot/on-demand/reserved, hours/month) against a
small hourly price table, and enforces this chapter's central policy:
a node pool that is missing any of the required cost-attribution tags
(team, project, environment) is REJECTED outright, no matter how cheap
or well-shaped it otherwise is -- exactly the behavior a Terraform
variable validation block enforces at plan time on a real cluster, just
simulated here against a batch of proposals before any Terraform is ever
written.

It also flags a softer, second kind of problem this chapter's Part 2
covers: a pool tagged as an "inference" workload sitting on spot/
preemptible capacity -- not rejected (a real cluster wouldn't reject this
either), just called out as a caution, since spot capacity being
reclaimed mid-request is a very different risk for a latency-sensitive
serving workload than it is for a checkpointed batch-training job.

No live cloud account, no Terraform binary -- everything is stdlib.

Run it:

    python gpu_cost_estimator.py price_table.json proposed_node_pools.json
"""

import json
import sys

REQUIRED_TAGS = ("team", "project", "environment")


def compute_monthly_cost(pool, price_table):
    """
    Return (monthly_cost, hourly_rate) for one proposed node pool.

    monthly_cost = count * hours_per_month * hourly_rate, where hourly_rate
    is looked up from price_table[pool["instance_type"]][pool["capacity_type"]].

    Raises a ValueError with a clear message if the instance_type isn't in
    price_table at all, or if capacity_type isn't one of the rates listed
    for that instance_type.
    """
    instance_type = pool["instance_type"]
    capacity_type = pool["capacity_type"]

    if instance_type not in price_table:
        raise ValueError(
            f"no price entry for instance_type {instance_type!r} "
            f"(pool {pool.get('name', '<unnamed>')!r})"
        )
    rates = price_table[instance_type]
    if capacity_type not in rates:
        raise ValueError(
            f"instance_type {instance_type!r} has no {capacity_type!r} rate "
            f"(pool {pool.get('name', '<unnamed>')!r}); available: "
            f"{sorted(rates)}"
        )

    hourly_rate = float(rates[capacity_type])
    monthly_cost = pool["count"] * pool["hours_per_month"] * hourly_rate
    return monthly_cost, hourly_rate


def check_required_tags(pool, required_tags=REQUIRED_TAGS):
    """
    Return (ok, missing) -- ok is True only if every tag key in
    required_tags is present in pool["tags"] AND has a non-empty value.
    missing is a list of the required tag keys that are absent or blank,
    in the same order as required_tags.
    """
    tags = pool.get("tags", {}) or {}
    missing = [key for key in required_tags if not tags.get(key)]
    return (len(missing) == 0, missing)


def workload_caution(pool):
    """
    Return a caution string, or None, for a workload/capacity_type mismatch
    worth flagging even on an otherwise-approved pool: a pool whose
    tags["workload"] == "inference" but whose capacity_type == "spot" -- a
    latency-sensitive workload sitting on reclaimable capacity, exactly the
    "bad fit" this chapter's Part 2 warns about. Returns None if there's
    nothing to flag (including when the "workload" tag is absent entirely).
    """
    tags = pool.get("tags", {}) or {}
    if tags.get("workload") == "inference" and pool.get("capacity_type") == "spot":
        return (
            'caution: spot capacity for a latency-sensitive "inference" '
            "workload is a risky mismatch (see lesson Part 2)"
        )
    return None


def estimate_costs(pools, price_table, required_tags=REQUIRED_TAGS):
    """
    Process every pool in `pools`, in order. For each pool:
      - Run check_required_tags. A pool missing any required tag is
        REJECTED outright -- per this chapter's policy, an untagged
        resource never gets provisioned, no matter how cheap or
        well-shaped it is. Its cost is still computed (it feeds the
        "flagged spend" total in the summary), but it's marked rejected.
      - Compute its monthly cost via compute_monthly_cost.
      - If tags are OK, also check workload_caution and attach it as a
        note (a caution does not reject the pool).

    Returns a list of dicts, one per pool:
      {"pool": <pool dict>, "monthly_cost": float, "hourly_rate": float,
       "approved": bool, "missing_tags": [str,...], "caution": str or None}
    """
    results = []
    for pool in pools:
        tags_ok, missing = check_required_tags(pool, required_tags)
        monthly_cost, hourly_rate = compute_monthly_cost(pool, price_table)
        caution = workload_caution(pool) if tags_ok else None
        results.append(
            {
                "pool": pool,
                "monthly_cost": monthly_cost,
                "hourly_rate": hourly_rate,
                "approved": tags_ok,
                "missing_tags": missing,
                "caution": caution,
            }
        )
    return results


# ---------------------------------------------------------------------------
# Everything below this line is loading, reporting, and the CLI entry point.
# ---------------------------------------------------------------------------

def load_price_table(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_proposed_node_pools(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def print_report(results):
    print("GPU Cost-Aware Provisioning Estimator")
    print("=" * 72)

    for r in results:
        pool = r["pool"]
        tag = "APPROVED" if r["approved"] else "REJECTED"
        print(
            f"  [{tag:8}] {pool['name']:<24} {pool['instance_type']:<13} "
            f"x{pool['count']:<3} {pool['capacity_type']:<10} "
            f"${r['monthly_cost']:.2f}/mo"
        )
        if not r["approved"]:
            print(
                "             -> missing required cost-attribution tag(s): "
                + ", ".join(r["missing_tags"])
            )
        if r["caution"]:
            print(f"             -> {r['caution']}")

    approved = [r for r in results if r["approved"]]
    rejected = [r for r in results if not r["approved"]]
    approved_spend = sum(r["monthly_cost"] for r in approved)
    flagged_spend = sum(r["monthly_cost"] for r in rejected)

    print("-" * 72)
    print(
        f"  Total pools: {len(results)}  |  Approved: {len(approved)}  |  "
        f"Rejected (untagged): {len(rejected)}"
    )
    print()
    print(f"  Approved monthly spend (would actually be provisioned): ${approved_spend:.2f}")
    print(f"  Flagged monthly spend (blocked by tagging policy):       ${flagged_spend:.2f}")
    print(
        "  Combined monthly spend if tagging were NOT enforced:     "
        f"${approved_spend + flagged_spend:.2f}"
    )


def main():
    if len(sys.argv) != 3:
        print("Usage: python gpu_cost_estimator.py <price_table.json> <proposed_node_pools.json>")
        return 2

    price_table = load_price_table(sys.argv[1])
    pools = load_proposed_node_pools(sys.argv[2])

    results = estimate_costs(pools, price_table)
    print_report(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
