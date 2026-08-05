#!/usr/bin/env python3
"""
Token-Cost Attribution Report -- Session 11.5, FinOps for AI.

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

This is Part 3 and Part 4 of Session 11.5 made concrete: watching one
aggregate "LLM API bill" number can't tell a popular, worthwhile feature
apart from a runaway job quietly burning money. Attribution -- breaking
that number down by team and feature -- is what makes the bill actionable,
and it's the prerequisite for both showback and chargeback.

Run it:

    python token_cost_report.py model_pricing.json api_usage_log.json
"""

import json
import statistics
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: request_cost
#
# `request` is one request dict from api_usage_log.json (has "model",
# "input_tokens", "output_tokens", among other fields).
# `pricing` is the loaded model_pricing.json dict -- pricing["models"] maps
# a model name to {"input_price_per_million_usd": ..., "output_price_per_million_usd": ...}.
#
# Return the total cost of this one request, in US dollars, as a float
# rounded to 6 decimal places.
#
#   cost = (input_tokens / 1_000_000) * input_price_per_million_usd
#        + (output_tokens / 1_000_000) * output_price_per_million_usd
#
# Look up the request's model in pricing["models"] by request["model"].
# ---------------------------------------------------------------------------
def request_cost(request, pricing):
    raise NotImplementedError("TODO 1: implement request_cost")


# ---------------------------------------------------------------------------
# TODO 2: aggregate_by_team_and_feature
#
# `requests` is the list of request dicts from api_usage_log.json.
# `pricing` is the loaded model_pricing.json dict.
#
# Return a nested dict:
#
#   {
#     "<team>": {
#       "<feature>": {
#         "request_count": <int>,
#         "total_cost": <float, rounded to 4 decimal places>
#       },
#       ...
#     },
#     ...
#   }
#
# Use request_cost() (TODO 1) to compute each request's cost, and sum by
# (team, feature). This is the step that turns one opaque aggregate bill
# into line items a specific team can actually own -- Session 11.5's
# Part 3 (token-cost attribution) made concrete.
# ---------------------------------------------------------------------------
def aggregate_by_team_and_feature(requests, pricing):
    raise NotImplementedError("TODO 2: implement aggregate_by_team_and_feature")


# ---------------------------------------------------------------------------
# TODO 3: detect_anomalies
#
# `requests` is the list of request dicts from api_usage_log.json.
# `pricing` is the loaded model_pricing.json dict.
# `multiplier` is a float threshold (default 4.0).
#
# For each TEAM (pool all of that team's requests together, regardless of
# feature), compute the MEDIAN request cost across that team's requests
# using statistics.median() -- median, not mean, because a mean is much
# more easily skewed by the very outlier you're trying to detect.
#
# Then flag any individual request whose cost is GREATER than
# `multiplier * that team's median cost`.
#
# Return a list of dicts, one per flagged request, each with:
#   {"id": ..., "team": ..., "feature": ..., "cost": <rounded to 6 decimals>,
#    "team_median_cost": <rounded to 6 decimals>, "threshold": <rounded to 6 decimals>}
#
# Hint: build a dict of team -> list of (request, cost) first, then compute
# the median per team, then walk the list again to decide what to flag.
# ---------------------------------------------------------------------------
def detect_anomalies(requests, pricing, multiplier=4.0):
    raise NotImplementedError("TODO 3: implement detect_anomalies")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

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
