#!/usr/bin/env python3
"""
Cost-Attribution Dashboard for a Multi-Team Shared GPU Cluster -- Session
11.6, Week 11 Lab: Mini Build Day -- reference solution.
"""

import argparse
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_team_totals(records):
    attributed = [r for r in records if r.get("team")]

    by_team = {}
    for r in attributed:
        by_team.setdefault(r["team"], []).append(r)

    totals = {}
    for team, team_records in by_team.items():
        team_cost = sum(r["cost_usd"] for r in team_records)

        by_service = {}
        for r in team_records:
            by_service.setdefault(r["service"], []).append(r)

        service_breakdown = {}
        for service, service_records in by_service.items():
            service_cost = sum(r["cost_usd"] for r in service_records)
            service_breakdown[service] = {
                "request_count": len(service_records),
                "gpu_hours": round(sum(r["gpu_hours"] for r in service_records), 4),
                "cost_usd": round(service_cost, 4),
                "cost_share_pct": round(service_cost / team_cost * 100, 2) if team_cost else 0.0,
            }

        totals[team] = {
            "request_count": len(team_records),
            "total_gpu_hours": round(sum(r["gpu_hours"] for r in team_records), 4),
            "total_gpu_cost_usd": round(sum(r["gpu_cost_usd"] for r in team_records), 4),
            "total_token_cost_usd": round(sum(r["token_cost_usd"] for r in team_records), 4),
            "total_cost_usd": round(team_cost, 4),
            "service_breakdown": service_breakdown,
        }

    return totals


def compute_budget_status(team_totals, team_budgets):
    status = {}
    for team, budget_info in team_budgets["teams"].items():
        budget_usd = budget_info["monthly_budget_usd"]
        actual_cost = team_totals.get(team, {}).get("total_cost_usd", 0.0)

        if budget_usd > 0:
            consumed_pct = actual_cost / budget_usd * 100
        else:
            consumed_pct = 0.0 if actual_cost == 0 else float("inf")

        status[team] = {
            "budget_usd": budget_usd,
            "actual_cost_usd": round(actual_cost, 4),
            "consumed_pct": round(consumed_pct, 2),
            "status": "OVER BUDGET" if actual_cost > budget_usd else "OK",
        }

    return status


def flag_unattributed_usage(records, team_budgets):
    unattributed = [r for r in records if not r.get("team")]
    total_cluster_cost = sum(r["cost_usd"] for r in records)
    total_unattributed_cost = sum(r["cost_usd"] for r in unattributed)

    pct_of_cluster_spend = (
        total_unattributed_cost / total_cluster_cost * 100 if total_cluster_cost else 0.0
    )
    warn_threshold_pct = team_budgets.get("unattributed_warn_threshold_pct", 5.0)

    return {
        "usage_ids": [r["usage_id"] for r in unattributed],
        "total_unattributed_cost_usd": round(total_unattributed_cost, 4),
        "total_cluster_cost_usd": round(total_cluster_cost, 4),
        "pct_of_cluster_spend": round(pct_of_cluster_spend, 2),
        "warn_threshold_pct": warn_threshold_pct,
        "flagged": pct_of_cluster_spend > warn_threshold_pct,
    }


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
