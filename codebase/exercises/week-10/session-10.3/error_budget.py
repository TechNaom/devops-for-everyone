#!/usr/bin/env python3
"""
Error Budget Calculator & Policy Decider -- Session 10.3, SLOs, SLAs & Error Budgets.

Session 10.2 gave you the instrumentation to MEASURE things -- latency,
errors, traffic. This script turns a measurement target (an SLO) and a
real incident history into the actual math an SRE conversation runs on:
how many minutes of "allowed to fail" does an SLO actually buy you, how
many of those minutes has this window already spent, and what should
happen next as a result -- not a vague feeling, a mechanical verdict.

Takes an `slo_config.json` (target percentage, measurement window in
days) and an `incident_log.json` (a list of incidents with start/end
timestamps, each representing a period the service was failing to meet
its SLI) and:

  1. computes the total error budget for the window, in minutes
  2. computes how much of that budget the incident log has already
     consumed
  3. decides a policy verdict from the remaining-budget percentage

Run it:

    python error_budget.py slo_config.json incident_log.json

Example:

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
    # Accepts "...Z" suffix (UTC) the way the sample data uses it.
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------
# TODO 1: compute_total_budget_minutes
#
# `slo_config` is the loaded slo_config.json dict. It has:
#   - "slo_target_pct": e.g. 99.9  (the SLO -- percentage of the window
#     the service is expected to meet its SLI)
#   - "window_days": e.g. 30       (the measurement window, in days)
#
# Return the total error budget for the window, IN MINUTES, as a float.
#
# The math: convert the window to minutes (window_days * 24 * 60), then
# take the allowed-failure fraction of it -- the fraction of the window
# the SLO does NOT require you to meet the target, i.e.
# (1 - slo_target_pct / 100) -- and multiply.
#
# Worked example: a 99.9% SLO over a 30-day window.
#   30 days = 30 * 24 * 60 = 43200 minutes in the window
#   allowed-failure fraction = 1 - 99.9/100 = 0.001
#   budget = 43200 * 0.001 = 43.2 minutes
#
# That's the whole point of an error budget: "99.9% available" sounds
# like a vague aspiration, but it is EXACTLY 43.2 minutes of allowed
# downtime a month -- a concrete, spendable number.
# ---------------------------------------------------------------------------
def compute_total_budget_minutes(slo_config):
    raise NotImplementedError("TODO 1: implement compute_total_budget_minutes")


# ---------------------------------------------------------------------------
# TODO 2: compute_consumed_minutes
#
# `incident_log` is the loaded incident_log.json dict. It has an
# "incidents" list; each incident has "start" and "end" ISO 8601
# timestamp strings (already parseable with parse_timestamp above).
#
# Return the TOTAL minutes of budget consumed across every incident in
# the list, as a float -- i.e. the sum of (end - start) for every
# incident, converted to minutes.
#
# Hint: parse both timestamps with parse_timestamp(), subtract to get a
# timedelta, then use .total_seconds() / 60 to get minutes for that one
# incident. Sum across all incidents.
# ---------------------------------------------------------------------------
def compute_consumed_minutes(incident_log):
    raise NotImplementedError("TODO 2: implement compute_consumed_minutes")


# ---------------------------------------------------------------------------
# TODO 3: decide_policy
#
# Given `total_budget_minutes` and `consumed_minutes` (both floats),
# compute the remaining budget and decide a policy verdict.
#
# Return a tuple: (verdict, remaining_minutes, remaining_pct)
#   - remaining_minutes = total_budget_minutes - consumed_minutes
#   - remaining_pct = (remaining_minutes / total_budget_minutes) * 100
#     (this can go negative if the incident log has consumed MORE than
#     the whole budget -- that's a real, valid state, not a bug: it
#     means the SLO itself has already been breached for this window)
#
# Verdict, based on remaining_pct, in this order (matches the lesson's
# error-budget-policy example: >=50% ship normally, 20-50% extra review,
# below 20% -- including negative, i.e. already overspent -- freeze):
#   - remaining_pct < 20:
#       "BUDGET_EXHAUSTED - freeze non-critical releases"
#   - remaining_pct < 50:
#       "BUDGET_LOW - reduce release risk"
#   - otherwise (remaining_pct >= 50):
#       "BUDGET_OK - normal release velocity"
# ---------------------------------------------------------------------------
def decide_policy(total_budget_minutes, consumed_minutes):
    raise NotImplementedError("TODO 3: implement decide_policy")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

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
