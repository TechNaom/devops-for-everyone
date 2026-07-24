"""
dora_metrics_full.py (Pro-path solution)

Session 1.2 project: compute all four DORA metrics from a messier, more
realistic dataset that includes rollbacks and failed deployments.

    - Deployment frequency
    - Lead time for changes
    - Change failure rate
    - Time to restore service

Run:
    python dora_metrics_full.py
"""

from datetime import datetime

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M"


def parse_timestamp(raw: str) -> datetime:
    return datetime.strptime(raw, TIMESTAMP_FORMAT)


# Every deployment the team ran over a two-week window. `outcome` is one of:
#   "success"  -- deployed cleanly, no incident
#   "rollback" -- caused an incident and was rolled back
# `restored_time` is only present for rollbacks -- when the team finished
# restoring service (rolling back cleanly or shipping a fix).
DEPLOYMENTS = [
    {"change": "Add checkout confirmation email", "commit_time": "2026-07-14 15:00", "deploy_time": "2026-07-15 09:20", "outcome": "success"},
    {"change": "Bump logging library version", "commit_time": "2026-07-15 11:00", "deploy_time": "2026-07-15 11:40", "outcome": "success"},
    {"change": "Update pricing page copy", "commit_time": "2026-07-16 09:00", "deploy_time": "2026-07-16 09:30", "outcome": "success"},
    {"change": "Add retry logic to payment webhook", "commit_time": "2026-07-16 14:00", "deploy_time": "2026-07-17 08:00", "outcome": "rollback", "restored_time": "2026-07-17 09:15"},
    {"change": "Fix flaky integration test", "commit_time": "2026-07-17 10:00", "deploy_time": "2026-07-17 10:15", "outcome": "success"},
    {"change": "Add new shipping-region config", "commit_time": "2026-07-18 13:00", "deploy_time": "2026-07-18 13:45", "outcome": "success"},
    {"change": "Migrate session store to new cache cluster", "commit_time": "2026-07-19 09:00", "deploy_time": "2026-07-19 09:50", "outcome": "rollback", "restored_time": "2026-07-19 13:40"},
    {"change": "Fix discount-code trailing whitespace bug", "commit_time": "2026-07-19 16:00", "deploy_time": "2026-07-19 16:25", "outcome": "success"},
    {"change": "Increase checkout API rate limit", "commit_time": "2026-07-20 10:00", "deploy_time": "2026-07-20 10:30", "outcome": "success"},
    {"change": "Add new payment provider webhook handler", "commit_time": "2026-07-21 08:00", "deploy_time": "2026-07-21 08:40", "outcome": "success"},
    {"change": "Refactor order-status state machine", "commit_time": "2026-07-21 15:00", "deploy_time": "2026-07-22 07:30", "outcome": "rollback", "restored_time": "2026-07-22 08:05"},
    {"change": "Update shipping-cost calculation", "commit_time": "2026-07-22 11:00", "deploy_time": "2026-07-22 11:35", "outcome": "success"},
    {"change": "Fix broken search-result pagination", "commit_time": "2026-07-23 09:00", "deploy_time": "2026-07-23 09:20", "outcome": "success"},
    {"change": "Add fraud-check step to checkout", "commit_time": "2026-07-23 14:00", "deploy_time": "2026-07-24 08:15", "outcome": "success"},
    {"change": "Roll back experimental recommendation widget", "commit_time": "2026-07-25 09:00", "deploy_time": "2026-07-25 09:10", "outcome": "success"},
]


def compute_lead_time_hours(commit_time: str, deploy_time: str) -> float:
    delta = parse_timestamp(deploy_time) - parse_timestamp(commit_time)
    return delta.total_seconds() / 3600


def compute_deployment_frequency(deployments: list) -> float:
    deploy_times = [parse_timestamp(d["deploy_time"]) for d in deployments]
    span_days = max((max(deploy_times) - min(deploy_times)).total_seconds() / 86400, 1.0)
    return len(deployments) / span_days


def compute_change_failure_rate(deployments: list) -> float:
    """Percentage of deployments whose outcome was a rollback."""
    failures = [d for d in deployments if d["outcome"] == "rollback"]
    return (len(failures) / len(deployments)) * 100


def compute_time_to_restore_hours(deployments: list) -> float:
    """
    Average hours between a rollback-causing deploy and that incident's
    restored_time, across every rollback in the dataset.
    """
    restore_times = []
    for d in deployments:
        if d["outcome"] != "rollback":
            continue
        incident_start = parse_timestamp(d["deploy_time"])
        restored_at = parse_timestamp(d["restored_time"])
        restore_times.append((restored_at - incident_start).total_seconds() / 3600)
    if not restore_times:
        return 0.0
    return sum(restore_times) / len(restore_times)


def main():
    lead_times = [compute_lead_time_hours(d["commit_time"], d["deploy_time"]) for d in DEPLOYMENTS]
    frequency = compute_deployment_frequency(DEPLOYMENTS)
    failure_rate = compute_change_failure_rate(DEPLOYMENTS)
    restore_hours = compute_time_to_restore_hours(DEPLOYMENTS)

    print("=== All four DORA metrics ===\n")
    print(f"Deployment frequency:     {frequency:.2f} deployments/day  ({len(DEPLOYMENTS)} deploys over the sample window)")
    print(f"Lead time for changes:    {sum(lead_times) / len(lead_times):.2f} hours (average)")
    print(f"Change failure rate:      {failure_rate:.1f}%  ({sum(1 for d in DEPLOYMENTS if d['outcome'] == 'rollback')} of {len(DEPLOYMENTS)} deploys rolled back)")
    print(f"Time to restore service:  {restore_hours:.2f} hours (average, across rollbacks only)")

    print("\n=== Rollback detail ===")
    for d in DEPLOYMENTS:
        if d["outcome"] == "rollback":
            incident_start = parse_timestamp(d["deploy_time"])
            restored_at = parse_timestamp(d["restored_time"])
            hours = (restored_at - incident_start).total_seconds() / 3600
            print(f"  {d['change']:<45} restored in {hours:5.2f} hours")


if __name__ == "__main__":
    main()
