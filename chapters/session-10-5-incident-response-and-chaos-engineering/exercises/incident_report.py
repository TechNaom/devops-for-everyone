#!/usr/bin/env python3
"""
On-Call Escalation & Runbook-Match Simulator -- Session 10.5, Incident
Response & Chaos Engineering.

Takes an on-call schedule (`oncall_schedule.json` -- primary/secondary per
rotation, with a response-time-limit threshold), a simulated incident
timeline (`incident_events.json`), and a runbook index (`runbooks.json`),
and produces an incident-response quality report for each incident:

  1. Whether escalation to the secondary SHOULD have triggered (the primary
     didn't acknowledge within the rotation's response-time limit), compared
     against whether escalation actually happened.
  2. Whether a runbook exists for the incident's type -- flagging a
     "no runbook -- improvising" gap when one doesn't.
  3. The total time-to-mitigation, from alert firing to mitigation.

This is the on-call-discipline half of Session 10.5: the golden-signals and
burn-rate machinery from Week 10's earlier sessions gets you a fast alert,
but a fast alert only produces a fast, well-run response if the on-call
system underneath it -- escalation paths, runbooks, rotation coverage --
actually works the way policy says it should. This report doesn't just
narrate what happened during each incident; it checks it against what
SHOULD have happened per policy, which is the whole point.

Run it:

    python incident_report.py oncall_schedule.json incident_events.json runbooks.json

"""

import json
import sys
from datetime import datetime


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_time(iso_string):
    if iso_string is None:
        return None
    return datetime.fromisoformat(iso_string.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------
# TODO 1: should_escalate
#
# `incident` is one incident dict from incident_events.json (already has its
# datetime fields parsed into `primary_paged_at`, `primary_acknowledged_at`,
# and `secondary_paged_at` -- see `main()` below for exactly what's parsed).
# `response_time_limit_minutes` is this incident's rotation's threshold
# (an int, e.g. 5).
#
# Return a tuple: (should_have_escalated: bool, actually_escalated: bool)
#
#   should_have_escalated is True if:
#     - primary_acknowledged_at is None (primary never acknowledged), OR
#     - the gap between primary_paged_at and primary_acknowledged_at, in
#       minutes, is GREATER than response_time_limit_minutes
#   Otherwise False.
#
#   actually_escalated is True if incident["secondary_paged_at"] is not None
#   (i.e. someone actually paged the secondary), False otherwise.
#
# Hint: (incident["primary_acknowledged_at"] - incident["primary_paged_at"])
# is a timedelta; `.total_seconds() / 60` gives you minutes.
# ---------------------------------------------------------------------------
def should_escalate(incident, response_time_limit_minutes):
    raise NotImplementedError("TODO 1: implement should_escalate")


# ---------------------------------------------------------------------------
# TODO 2: check_runbook
#
# `incident_type` is a string (e.g. "database-lock").
# `runbooks` is the loaded runbooks.json dict -- runbooks["runbooks"] maps
# incident_type -> a path string.
#
# Return a tuple: (exists: bool, message: str)
#   - If incident_type is a key in runbooks["runbooks"]:
#       (True, f"runbook available: {path}")
#   - If not:
#       (False, "no runbook -- improvising")
# ---------------------------------------------------------------------------
def check_runbook(incident_type, runbooks):
    raise NotImplementedError("TODO 2: implement check_runbook")


# ---------------------------------------------------------------------------
# TODO 3: time_to_mitigation_minutes
#
# `incident` is one incident dict, with `alert_fired_at` and `mitigated_at`
# already parsed into datetimes.
#
# Return the total time from alert_fired_at to mitigated_at, in minutes,
# as a float (round to 1 decimal place with round(x, 1)).
# ---------------------------------------------------------------------------
def time_to_mitigation_minutes(incident):
    raise NotImplementedError("TODO 3: implement time_to_mitigation_minutes")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) != 4:
        print("Usage: python incident_report.py <oncall_schedule.json> <incident_events.json> <runbooks.json>")
        return 1

    schedule = load_json(sys.argv[1])
    events = load_json(sys.argv[2])
    runbooks = load_json(sys.argv[3])

    gaps_found = []

    print("Incident Response Quality Report")
    print("=================================")

    for incident in events["incidents"]:
        # Parse the time fields in place.
        for field in ("alert_fired_at", "primary_paged_at", "primary_acknowledged_at",
                      "secondary_paged_at", "secondary_acknowledged_at", "mitigated_at"):
            incident[field] = parse_time(incident.get(field))

        rotation_name = incident["rotation"]
        rotation = schedule["rotations"][rotation_name]
        limit = rotation["response_time_limit_minutes"]

        should_have, actually_did = should_escalate(incident, limit)
        runbook_exists, runbook_msg = check_runbook(incident["incident_type"], runbooks)
        mitigation_minutes = time_to_mitigation_minutes(incident)

        print(f"\n{incident['id']} -- {incident['incident_type']} ({rotation_name})")
        print(f"  Time to mitigation: {mitigation_minutes} min")
        print(f"  Runbook:            {runbook_msg}")

        if should_have and not actually_did:
            gap = (f"{incident['id']}: primary breached the {limit}-minute response "
                   f"window but escalation to the secondary never happened")
            print(f"  Escalation:          SHOULD have escalated -- did not (GAP)")
            gaps_found.append(gap)
        elif should_have and actually_did:
            print(f"  Escalation:          correctly escalated to secondary")
        elif not should_have and actually_did:
            print(f"  Escalation:          escalated even though primary was within window (unnecessary)")
        else:
            print(f"  Escalation:          not needed -- primary acknowledged within window")

        if not runbook_exists:
            gaps_found.append(f"{incident['id']}: no runbook for '{incident['incident_type']}' -- on-call improvised")

    print("\n" + "=" * 33)
    print(f"Process gaps found: {len(gaps_found)}")
    for gap in gaps_found:
        print(f"  - {gap}")
    if not gaps_found:
        print("  (none -- every incident followed policy)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
