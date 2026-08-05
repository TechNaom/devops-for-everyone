#!/usr/bin/env python3
"""
Secrets Sprawl Auditor -- Session 11.2, Secrets Management -- reference
solution.

Turns a raw secrets inventory (secrets_inventory.json) into a sprawl
report, a per-secret blast-radius calculation, and a rotation-risk report.

Run it:

    python audit_secrets.py secrets_inventory.json
    python audit_secrets.py secrets_inventory.json --blast-radius sec-001
"""

import json
import sys


def load_secrets(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["secrets"]


def find_sprawl_violations(secrets):
    return sorted(
        [s for s in secrets if s["location"] != "vault"],
        key=lambda s: s["secret_id"],
    )


def compute_blast_radius(secrets, secret_id):
    match = next((s for s in secrets if s["secret_id"] == secret_id), None)
    if match is None:
        return None

    is_unbounded = "*" in match["scope"]

    return {
        "secret_id": match["secret_id"],
        "name": match["name"],
        "secret_type": match["secret_type"],
        "leaked": match["leaked"],
        "is_unbounded": is_unbounded,
        "services_at_risk": "ALL SERVICES (unscoped)" if is_unbounded else match["scope"],
        "num_services_at_risk": None if is_unbounded else len(match["scope"]),
        "monthly_cost_usd_at_risk": match["monthly_cost_usd_if_abused"],
    }


def rotation_risk_report(secrets, max_days=90):
    def is_at_risk(s):
        return (
            s["leaked"]
            or s["last_rotated_days_ago"] is None
            or s["last_rotated_days_ago"] > max_days
        )

    def sort_key(s):
        # Leaked first, then "never rotated" (None treated as worst),
        # then by days-since-rotation descending.
        leaked_rank = 0 if s["leaked"] else 1
        days = s["last_rotated_days_ago"]
        days_rank = -1 if days is None else -days
        return (leaked_rank, days_rank)

    at_risk = [s for s in secrets if is_at_risk(s)]
    return sorted(at_risk, key=sort_key)


# ---------------------------------------------------------------------------

def print_sprawl_report(secrets):
    violations = find_sprawl_violations(secrets)
    total = len(secrets)

    print("Secrets Sprawl Report")
    print("======================")
    print(f"Total secrets tracked: {total}")
    print(f"Outside the vault:     {len(violations)} "
          f"({round(len(violations) / total * 100, 1)}%)")
    print()
    for s in violations:
        print(f"  [{s['secret_id']}] {s['name']:35s} location={s['location']:22s} "
              f"scope={s['scope']}")


def print_rotation_report(secrets, max_days=90):
    at_risk = rotation_risk_report(secrets, max_days)
    print()
    print(f"Rotation Risk Report (threshold: {max_days} days)")
    print("=====================================" + "=" * len(str(max_days)))
    print(f"{len(at_risk)} of {len(secrets)} secrets are leaked, never rotated, "
          f"or overdue.")
    print()
    for s in at_risk:
        days = s["last_rotated_days_ago"]
        days_str = "never rotated" if days is None else f"{days} days ago"
        leaked_str = "LEAKED" if s["leaked"] else "not leaked"
        print(f"  [{s['secret_id']}] {s['name']:35s} last_rotated={days_str:16s} "
              f"({leaked_str})")


def print_blast_radius(secrets, secret_id):
    result = compute_blast_radius(secrets, secret_id)
    print()
    print(f"Blast Radius: {secret_id}")
    print("=================" + "=" * len(secret_id))
    if result is None:
        print(f"No secret found with id {secret_id}.")
        return
    print(f"Name:              {result['name']}")
    print(f"Type:              {result['secret_type']}")
    print(f"Leaked:            {result['leaked']}")
    print(f"Unbounded scope:   {result['is_unbounded']}")
    print(f"Services at risk:  {result['services_at_risk']}")
    print(f"Monthly cost at risk if abused: ${result['monthly_cost_usd_at_risk']:,}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python audit_secrets.py <secrets_inventory.json> [--blast-radius <secret_id>]")
        return 1

    secrets = load_secrets(sys.argv[1])

    print_sprawl_report(secrets)
    print_rotation_report(secrets)

    if len(sys.argv) >= 4 and sys.argv[2] == "--blast-radius":
        print_blast_radius(secrets, sys.argv[3])

    return 0


if __name__ == "__main__":
    sys.exit(main())
