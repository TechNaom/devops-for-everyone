"""
dora_metrics.py

Session 1.2 exercise: compute two of the four DORA metrics --
deployment frequency and lead time for changes -- from a sample list of
deployment records. No API calls, no dependencies beyond the standard
library.

Fill in the two TODO functions below, then run:

    python dora_metrics.py
"""

from datetime import datetime

# Each record is one change that made it to production:
#   commit_time -- when the change was committed to source control
#   deploy_time -- when that change finished deploying to production
#
# Timestamps use ISO 8601 format: "YYYY-MM-DD HH:MM"
SAMPLE_DEPLOYMENTS = [
    {"change": "Fix discount-code trailing whitespace bug", "commit_time": "2026-07-14 10:00", "deploy_time": "2026-07-14 10:25"},
    {"change": "Add checkout confirmation email", "commit_time": "2026-07-14 15:00", "deploy_time": "2026-07-15 09:20"},
    {"change": "Bump logging library version", "commit_time": "2026-07-15 11:00", "deploy_time": "2026-07-15 11:40"},
    {"change": "Update pricing page copy", "commit_time": "2026-07-16 09:00", "deploy_time": "2026-07-16 09:30"},
    {"change": "Add retry logic to payment webhook", "commit_time": "2026-07-16 14:00", "deploy_time": "2026-07-17 08:00"},
    {"change": "Fix flaky integration test", "commit_time": "2026-07-17 10:00", "deploy_time": "2026-07-17 10:15"},
    {"change": "Add new shipping-region config", "commit_time": "2026-07-18 13:00", "deploy_time": "2026-07-18 13:45"},
]

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M"


def parse_timestamp(raw: str) -> datetime:
    """Parse an ISO-ish 'YYYY-MM-DD HH:MM' string into a datetime object."""
    return datetime.strptime(raw, TIMESTAMP_FORMAT)


def compute_lead_time_hours(commit_time: str, deploy_time: str) -> float:
    """
    Return the lead time for a single change, in hours, as a float.

    Lead time for changes = the time from a commit landing to that change
    running successfully in production.

    # TODO: parse both timestamps and return the difference in hours.
    # Hint: subtracting two datetime objects gives you a timedelta;
    # timedelta.total_seconds() / 3600 gives you hours.
    """
    raise NotImplementedError("compute_lead_time_hours is not implemented yet")


def compute_deployment_frequency(deploy_timestamps: list) -> float:
    """
    Return the average number of deployments per day across the span the
    given deploy timestamps cover.

    Deployment frequency = how often an organization successfully releases
    to production, typically expressed as deployments per day.

    # TODO:
    #   1. Parse every timestamp in deploy_timestamps.
    #   2. Find the earliest and latest deploy time.
    #   3. Compute the number of days between them (use at least 1 day,
    #      even if all deploys happened on the same calendar day, to avoid
    #      dividing by zero).
    #   4. Return len(deploy_timestamps) / number_of_days.
    """
    raise NotImplementedError("compute_deployment_frequency is not implemented yet")


def main():
    print("=== Lead time for changes ===")
    lead_times = []
    for record in SAMPLE_DEPLOYMENTS:
        hours = compute_lead_time_hours(record["commit_time"], record["deploy_time"])
        lead_times.append(hours)
        print(f"  {record['change']:<45} lead time: {hours:6.2f} hours")

    average_lead_time = sum(lead_times) / len(lead_times)
    print(f"\n  Average lead time for changes: {average_lead_time:.2f} hours")

    print("\n=== Deployment frequency ===")
    deploy_timestamps = [record["deploy_time"] for record in SAMPLE_DEPLOYMENTS]
    frequency = compute_deployment_frequency(deploy_timestamps)
    print(f"  {len(deploy_timestamps)} deployments observed")
    print(f"  Deployment frequency: {frequency:.2f} deployments/day")


if __name__ == "__main__":
    main()
