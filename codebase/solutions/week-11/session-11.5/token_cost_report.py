#!/usr/bin/env python3
"""
Token-Cost Attribution Report -- Session 11.5, FinOps for AI. (SOLUTION)

Takes a raw API usage log (`api_usage_log.json` -- individual requests with
team, feature, model, and input/output token counts) and a pricing table
(`model_pricing.json` -- per-model price per million input/output tokens),
and produces:

  1. A per-request cost.
  2. A per-team, per-feature cost breakdown -- turning one opaque aggregate
     bill into line items a specific team can actually own.
  3. A cost-anomaly flag for any request whose cost is a clear outlier
     against its own team's typical request cost -- the same signal that
     would catch a prompt-injection-triggered runaway retry loop (Session
     11.4 territory) far faster than a monthly bill review.

Run it:

    python token_cost_report.py model_pricing.json api_usage_log.json
"""

import json
import statistics
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def request_cost(request, pricing):
    model = pricing["models"][request["model"]]
    input_cost = (request["input_tokens"] / 1_000_000) * model["input_price_per_million_usd"]
    output_cost = (request["output_tokens"] / 1_000_000) * model["output_price_per_million_usd"]
    return round(input_cost + output_cost, 6)


def aggregate_by_team_and_feature(requests, pricing):
    breakdown = {}
    for request in requests:
        team = request["team"]
        feature = request["feature"]
        cost = request_cost(request, pricing)

        breakdown.setdefault(team, {})
        breakdown[team].setdefault(feature, {"request_count": 0, "total_cost": 0.0})
        breakdown[team][feature]["request_count"] += 1
        breakdown[team][feature]["total_cost"] += cost

    for team in breakdown:
        for feature in breakdown[team]:
            breakdown[team][feature]["total_cost"] = round(breakdown[team][feature]["total_cost"], 4)

    return breakdown


def detect_anomalies(requests, pricing, multiplier=4.0):
    costs_by_team = {}
    for request in requests:
        team = request["team"]
        cost = request_cost(request, pricing)
        costs_by_team.setdefault(team, []).append((request, cost))

    medians = {
        team: statistics.median(cost for _, cost in entries)
        for team, entries in costs_by_team.items()
    }

    anomalies = []
    for team, entries in costs_by_team.items():
        median_cost = medians[team]
        threshold = multiplier * median_cost
        for request, cost in entries:
            if cost > threshold:
                anomalies.append({
                    "id": request["id"],
                    "team": team,
                    "feature": request["feature"],
                    "cost": round(cost, 6),
                    "team_median_cost": round(median_cost, 6),
                    "threshold": round(threshold, 6),
                })

    return anomalies


def main():
    if len(sys.argv) != 3:
        print("Usage: python token_cost_report.py <model_pricing.json> <api_usage_log.json>")
        return 1

    pricing = load_json(sys.argv[1])
    log = load_json(sys.argv[2])
    requests = log["requests"]

    print("Token-Cost Attribution Report")
    print("==============================")

    breakdown = aggregate_by_team_and_feature(requests, pricing)

    grand_total = 0.0
    for team in sorted(breakdown):
        print(f"\n{team}")
        for feature in sorted(breakdown[team]):
            stats = breakdown[team][feature]
            print(f"  {feature:<24} {stats['request_count']:>3} requests   ${stats['total_cost']:.4f}")
            grand_total += stats["total_cost"]

    print(f"\nAggregate spend across all teams: ${grand_total:.4f}")
    print("(This one number is exactly what a monthly bill review would show --")
    print(" and exactly what it can't tell you which team or feature is behind.)")

    anomalies = detect_anomalies(requests, pricing)

    print("\n==============================")
    print(f"Cost anomalies flagged: {len(anomalies)}")
    if not anomalies:
        print("  (none -- every request was within a normal range for its team)")
    for a in anomalies:
        print(f"  - {a['id']} ({a['team']} / {a['feature']}): "
              f"${a['cost']:.6f} vs. team median ${a['team_median_cost']:.6f} "
              f"(threshold ${a['threshold']:.6f})")

    return 0


if __name__ == "__main__":
    sys.exit(main())
