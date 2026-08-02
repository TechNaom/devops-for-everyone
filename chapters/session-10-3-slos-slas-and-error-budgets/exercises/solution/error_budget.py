#!/usr/bin/env python3
"""
Error Budget Calculator & Policy Decider -- Session 10.3, SLOs, SLAs & Error
Budgets -- reference solution.

Takes an `slo_config.json` (target percentage, measurement window in days)
and an `incident_log.json` (a list of incidents with start/end timestamps)
and computes the total error budget for the window, how much of it the
incident log has consumed, and a policy verdict from the remaining
percentage.

Run it:

    python error_budget.py slo_config.json incident_log.json
"""

import json
import sys
from datetime import datetime

MINUTES_PER_DAY = 24 * 60


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_timestamp(iso_string):
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


def compute_total_budget_minutes(slo_config):
    window_minutes = slo_config["window_days"] * MINUTES_PER_DAY
    allowed_fraction = 1 - slo_config["slo_target_pct"] / 100
    return window_minutes * allowed_fraction


def compute_consumed_minutes(incident_log):
    total = 0.0
    for incident in incident_log.get("incidents", []):
        start = parse_timestamp(incident["start"])
        end = parse_timestamp(incident["end"])
        total += (end - start).total_seconds() / 60
    return total


def decide_policy(total_budget_minutes, consumed_minutes):
    remaining_minutes = total_budget_minutes - consumed_minutes
    remaining_pct = (remaining_minutes / total_budget_minutes) * 100

    if remaining_pct < 20:
        verdict = "BUDGET_EXHAUSTED - freeze non-critical releases"
    elif remaining_pct < 50:
        verdict = "BUDGET_LOW - reduce release risk"
    else:
        verdict = "BUDGET_OK - normal release velocity"

    return verdict, remaining_minutes, remaining_pct


def main():
    if len(sys.argv) != 3:
        print("Usage: python error_budget.py <slo_config.json> <incident_log.json>")
        return 1

    slo_config = load_json(sys.argv[1])
    incident_log = load_json(sys.argv[2])

    total_budget = compute_total_budget_minutes(slo_config)
    consumed = compute_consumed_minutes(incident_log)
    verdict, remaining_minutes, remaining_pct = decide_policy(total_budget, consumed)

    print("Error Budget Report")
    print("====================")
    print(f"Service:        {slo_config.get('service', 'unknown')}")
    print(f"SLO:            {slo_config.get('slo_target_pct')}% over a {slo_config.get('window_days')}-day window "
          f"({slo_config.get('slo_name', 'SLO')})")
    print()
    window_minutes = slo_config["window_days"] * MINUTES_PER_DAY
    allowed_fraction = round(1 - slo_config["slo_target_pct"] / 100, 6)
    print("The math:")
    print(f"  window minutes    = {slo_config['window_days']} days * 24 * 60 = {window_minutes} minutes")
    print(f"  allowed failure   = 1 - {slo_config['slo_target_pct']}/100 = {allowed_fraction}")
    print(f"  total budget      = {window_minutes} * {allowed_fraction} = {total_budget:.2f} minutes")
    print()
    print(f"Incidents in this window: {len(incident_log.get('incidents', []))}")
    for inc in incident_log.get("incidents", []):
        start = parse_timestamp(inc["start"])
        end = parse_timestamp(inc["end"])
        minutes = (end - start).total_seconds() / 60
        print(f"  - {inc.get('id', '?')}: {minutes:.1f} min -- {inc.get('description', '')}")
    print(f"Total consumed:  {consumed:.2f} minutes")
    print()
    print(f"Remaining budget: {remaining_minutes:.2f} minutes ({remaining_pct:.1f}% of total budget)")
    print()
    print(f"Verdict: {verdict}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
