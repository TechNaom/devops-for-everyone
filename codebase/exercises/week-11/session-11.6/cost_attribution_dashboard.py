#!/usr/bin/env python3
"""
Cost-Attribution Dashboard for a Multi-Team Shared GPU Cluster -- Session
11.6, Week 11 Lab: Mini Build Day.

This is the week's synthesis build: one small tool that answers the
question Session 11.5 spent a whole session building the case for --
"who actually spent this?" -- for a shared GPU cluster serving multiple
teams' AI workloads. It reconciles a simulated usage log against each
team's budget, computing:

  - a per-team, per-service cost breakdown (never blending one service's
    spend into another's, the same aggregation-hides-detail discipline
    Week 10 built for latency and quality),
  - each team's budget status (showback/chargeback math -- how much of
    what was actually spent, against how much was allowed),
  - and, critically, how much of the cluster's total spend can't be
    attributed to any team at all -- the untagged-usage problem 11.5
    argues every real shared-infrastructure cost model eventually hits.

Takes:
  - `cluster_usage_log.json` -- a simulated structured log of GPU usage
    records from a shared cluster. Each entry already carries the fields
    a real usage-metering layer would have captured at call time (the
    same "capture cost AT THE EVENT, not reconstructed later from a
    monthly bill" discipline Week 10 built for token cost, now applied to
    GPU-hours): `usage_id`, `team` (a string, or `null` if the job that
    consumed the GPU was never tagged with an owning team), `service`,
    `gpu_type`, `gpu_hours`, `gpu_cost_usd`, `input_tokens`,
    `output_tokens`, `token_cost_usd`, `cost_usd` (the record's full
    cost -- `gpu_cost_usd + token_cost_usd`), and `timestamp`.
  - `team_budgets.json` -- `period_label`, `unattributed_warn_threshold_pct`
    (a percentage, e.g. `5.0`), and a `teams` dict mapping each known
    team name to `{"monthly_budget_usd": ...}`.

This script computes, in order:

    1. A PER-TEAM, PER-SERVICE breakdown of cost and GPU-hours --
       because a single blended cost number for a whole team can hide
       exactly the one service inside it that's actually driving the
       spend (the same aggregation-hides-detail point Week 10 built for
       per-model latency and quality, applied one layer up to cost).
    2. Each team's budget status against `team_budgets.json` -- actual
       spend as a percentage of the team's monthly budget, and whether
       that team is over or within budget.
    3. Unattributed usage -- every record with no `team` tag, its total
       cost, and what percentage of the *entire cluster's* spend that
       represents. This is 11.5's central "who spent this?" problem made
       concrete: cost nobody can attribute to a team is cost nobody is
       accountable for, and a dashboard that silently drops untagged
       records instead of surfacing them hides exactly the gap a real
       FinOps practice needs visible.

Run it:

    python cost_attribution_dashboard.py cluster_usage_log.json team_budgets.json
"""

import argparse
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: compute_team_totals
#
# `records` is the full list of usage records loaded from
# cluster_usage_log.json.
#
# Only consider records that HAVE a team tag -- a record where
# `record["team"]` is `None` (or falsy) belongs to nobody yet and must be
# excluded here entirely; TODO 3 (`flag_unattributed_usage`) is the only
# place those records get handled.
#
# Return a dict keyed by team name. Each value is a dict with exactly
# these keys:
#   - "request_count": int -- number of usage records for this team
#   - "total_gpu_hours": float -- sum of `gpu_hours` for this team
#   - "total_gpu_cost_usd": float -- sum of `gpu_cost_usd` for this team
#   - "total_token_cost_usd": float -- sum of `token_cost_usd` for this team
#   - "total_cost_usd": float -- sum of `cost_usd` for this team
#   - "service_breakdown": a dict keyed by `service` name, GROUPED WITHIN
#     this team's own records. Each value is a dict with:
#       - "request_count": int
#       - "gpu_hours": float -- sum of `gpu_hours` for this service
#       - "cost_usd": float -- sum of `cost_usd` for this service
#       - "cost_share_pct": float -- this service's cost as a percentage
#         of the TEAM's total cost (0.0 if the team's total cost is 0)
#
# This is Week 10's aggregation-hides-detail point, applied to cost: a
# single blended per-team number can make a team look like an ordinary,
# evenly-spread cost center while one specific service inside it (a
# runaway batch job, an oversized retraining run) is the actual driver.
# Group by `service` WITHIN each team's own records before computing
# anything -- don't compute one number per team and call it done.
# ---------------------------------------------------------------------------
def compute_team_totals(records):
    raise NotImplementedError("TODO 1: implement compute_team_totals")


# ---------------------------------------------------------------------------
# TODO 2: compute_budget_status
#
# `team_totals` is the dict returned by compute_team_totals (above).
# `team_budgets` is the full loaded team_budgets.json dict --
# {"period_label": ..., "unattributed_warn_threshold_pct": ...,
# "teams": {team_name: {"monthly_budget_usd": ...}, ...}}.
#
# For EVERY team listed in team_budgets["teams"] (not just the ones with
# usage this period -- a team with a budget and zero usage is a valid,
# reportable state, not a missing key), return a dict keyed by team name.
# Each value is a dict with exactly these keys:
#   - "budget_usd": float -- the team's monthly_budget_usd, unchanged
#   - "actual_cost_usd": float -- this team's total_cost_usd from
#     team_totals, or 0.0 if the team has no usage records this period
#   - "consumed_pct": float -- (actual_cost_usd / budget_usd * 100) if
#     budget_usd > 0, else (0.0 if actual_cost_usd == 0 else float("inf")).
#     Don't divide by zero.
#   - "status": "OVER BUDGET" if actual_cost_usd > budget_usd, else "OK"
#
# This is showback/chargeback math, made real and spendable the same way
# Week 10 turned an SLO target into an actual error-budget number -- a
# budget that's never checked against real, attributed spend is just an
# aspiration, not a control.
# ---------------------------------------------------------------------------
def compute_budget_status(team_totals, team_budgets):
    raise NotImplementedError("TODO 2: implement compute_budget_status")


# ---------------------------------------------------------------------------
# TODO 3: flag_unattributed_usage
#
# `records` is the full list of usage records. `team_budgets` is the full
# loaded team_budgets.json dict (you need
# `team_budgets["unattributed_warn_threshold_pct"]` here).
#
# A record is "unattributed" if `record["team"]` is `None` (or falsy) --
# GPU and token usage that happened, cost real money, but was never
# tagged with an owning team. This is 11.5's central problem: cost that
# can't be attributed is cost nobody is accountable for.
#
# Return a dict with exactly these keys:
#   - "usage_ids": list[str] -- the `usage_id` of every unattributed record
#   - "total_unattributed_cost_usd": float -- sum of `cost_usd` across
#     every unattributed record
#   - "total_cluster_cost_usd": float -- sum of `cost_usd` across ALL
#     records in the whole log (attributed AND unattributed)
#   - "pct_of_cluster_spend": float -- total_unattributed_cost_usd as a
#     percentage of total_cluster_cost_usd (0.0 if the cluster had zero
#     total spend -- don't divide by zero)
#   - "warn_threshold_pct": float -- team_budgets["unattributed_warn_threshold_pct"],
#     unchanged
#   - "flagged": bool -- True if pct_of_cluster_spend is strictly greater
#     than warn_threshold_pct, else False
#
# A dashboard that silently drops untagged records instead of surfacing
# them as a real, sized, flaggable number hides exactly the gap a real
# FinOps practice needs visible -- the same instinct as never computing a
# quality SLI at all rather than reporting it and finding it's over
# budget.
# ---------------------------------------------------------------------------
def flag_unattributed_usage(records, team_budgets):
    raise NotImplementedError("TODO 3: implement flag_unattributed_usage")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(team_totals, budget_status, unattributed_report, period_label):
    print("Cost-Attribution Dashboard")
    print("===========================")
    print(f"Period: {period_label}")
    print()

    print("Per-team spend and budget status:")
    for team, status in budget_status.items():
        totals = team_totals.get(team, {})
        print(f"  {team}")
        print(f"    total_cost_usd=${status['actual_cost_usd']:.2f}  budget_usd=${status['budget_usd']:.2f}")
        print(f"    consumed={status['consumed_pct']:.1f}%  status={status['status']}")
        if totals:
            print(f"    gpu_hours={totals['total_gpu_hours']:.2f}  requests={totals['request_count']}")
            for service, s in totals["service_breakdown"].items():
                print(f"      - {service}: ${s['cost_usd']:.2f} ({s['cost_share_pct']:.1f}% of team spend, {s['gpu_hours']:.2f} GPU-hrs)")
    print()

    print("Unattributed usage (\"who spent this?\"):")
    print(f"  {len(unattributed_report['usage_ids'])} usage records with no team tag: {unattributed_report['usage_ids']}")
    print(f"  total_unattributed_cost_usd=${unattributed_report['total_unattributed_cost_usd']:.2f}")
    print(f"  pct_of_cluster_spend={unattributed_report['pct_of_cluster_spend']:.2f}% (warn threshold: {unattributed_report['warn_threshold_pct']:.1f}%)")
    print(f"  flagged={unattributed_report['flagged']}")


def main():
    parser = argparse.ArgumentParser(
        description="Build a cost-attribution dashboard for a multi-team shared GPU cluster."
    )
    parser.add_argument("cluster_usage_log", help="path to cluster_usage_log.json")
    parser.add_argument("team_budgets", help="path to team_budgets.json")
    parser.add_argument(
        "--report-out",
        default="cost_attribution_report.json",
        help="where to write the full computed report as JSON (default: cost_attribution_report.json)",
    )
    args = parser.parse_args()

    records = load_json(args.cluster_usage_log)
    team_budgets = load_json(args.team_budgets)

    team_totals = compute_team_totals(records)
    budget_status = compute_budget_status(team_totals, team_budgets)
    unattributed_report = flag_unattributed_usage(records, team_budgets)

    print_report(team_totals, budget_status, unattributed_report, team_budgets.get("period_label", ""))

    report = {
        "period_label": team_budgets.get("period_label", ""),
        "team_totals": team_totals,
        "budget_status": budget_status,
        "unattributed_usage": unattributed_report,
    }
    with open(args.report_out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")

    print(f"\nWrote full report to {args.report_out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
