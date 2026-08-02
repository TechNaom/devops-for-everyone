#!/usr/bin/env python3
"""
On-Call Escalation & Runbook-Match Simulator -- Session 10.5, Incident
Response & Chaos Engineering -- reference solution.

Takes an on-call schedule (`oncall_schedule.json`), a simulated incident
timeline (`incident_events.json`), and a runbook index (`runbooks.json`),
and produces an incident-response quality report for each incident,
flagging process gaps against policy.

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


def should_escalate(incident, response_time_limit_minutes):
    ack = incident["primary_acknowledged_at"]
    paged = incident["primary_paged_at"]

    if ack is None:
        should_have_escalated = True
    else:
        minutes_to_ack = (ack - paged).total_seconds() / 60
        should_have_escalated = minutes_to_ack > response_time_limit_minutes

    actually_escalated = incident["secondary_paged_at"] is not None

    return should_have_escalated, actually_escalated


def check_runbook(incident_type, runbooks):
    known = runbooks["runbooks"]
    if incident_type in known:
        return True, f"runbook available: {known[incident_type]}"
    return False, "no runbook -- improvising"


def time_to_mitigation_minutes(incident):
    delta = incident["mitigated_at"] - incident["alert_fired_at"]
    return round(delta.total_seconds() / 60, 1)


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
