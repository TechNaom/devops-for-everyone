#!/usr/bin/env python3
"""
Secrets Sprawl Auditor -- Session 11.2, Secrets Management.

`secrets_inventory.json` simulates a mid-size org's secrets: 15 credentials
of various types (LLM API keys, database credentials, cloud IAM keys, a
publishing token, a webhook secret), some sitting properly in a vault, some
scattered across committed `.env` files, hardcoded strings, and echoed CI
logs -- exactly the sprawl Sub-topic 1 of the lesson argues is structural,
not a discipline failure.

Your job is to implement three functions that turn that raw inventory into
the three things this chapter is actually about:

  1. find_sprawl_violations -- which secrets live outside the vault at all,
                                 the concrete, countable version of "secrets
                                 sprawl."
  2. compute_blast_radius    -- given one secret, how far would a leak of
                                 it actually reach: which services, and how
                                 much money, per Sub-topic 4's scoping
                                 argument.
  3. rotation_risk_report     -- which secrets are leaked, never rotated, or
                                 rotated too long ago -- the concrete version
                                 of "a leaked secret with no rotation plan
                                 means unbounded blast radius" from
                                 Sub-topic 3.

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


# ---------------------------------------------------------------------------
# TODO 1: find_sprawl_violations
#
# `secrets` is the list of secret dicts loaded from secrets_inventory.json.
# Each secret has a "location" field, one of: "vault", "env_file_committed",
# "hardcoded_in_code", "ci_log_echoed".
#
# Return a list of every secret dict whose "location" is NOT "vault" --
# i.e., every secret currently living somewhere that isn't a centrally
# managed, audited, rotatable store. Sort the result by "secret_id".
#
# This is deliberately simple to implement. That's the chapter's point:
# the audit itself is trivial once every secret's location is a field you
# can filter on -- the hard part was never the query, it's that most orgs
# have never actually built the inventory to query in the first place.
# ---------------------------------------------------------------------------
def find_sprawl_violations(secrets):
    raise NotImplementedError("TODO 1: implement find_sprawl_violations")


# ---------------------------------------------------------------------------
# TODO 2: compute_blast_radius
#
# `secrets` is the list of secret dicts. `secret_id` is the ID to look up.
#
# Find the matching secret (return None if no secret has that ID). A
# secret's "scope" field is a list of service names it's valid for -- OR
# the single-element list ["*"], meaning "every service in the org can use
# this secret," i.e. it's completely unscoped.
#
# Return a dict shaped exactly like this:
#
#   {
#     "secret_id": <str>,
#     "name": <str>,
#     "secret_type": <str>,
#     "leaked": <bool>,
#     "is_unbounded": <bool>,        # True if scope == ["*"]
#     "services_at_risk": <"ALL SERVICES (unscoped)" if unbounded,
#                           else the scope list itself>,
#     "num_services_at_risk": <None if unbounded, else len(scope)>,
#     "monthly_cost_usd_at_risk": <the secret's "monthly_cost_usd_if_abused">,
#   }
#
# This is the concrete version of the AI-specific angle from Sub-topic 4:
# an LLM API key with scope ["*"] means one compromised key can run up
# unbounded spend across every service in the org, not just the one that
# actually needed it.
# ---------------------------------------------------------------------------
def compute_blast_radius(secrets, secret_id):
    raise NotImplementedError("TODO 2: implement compute_blast_radius")


# ---------------------------------------------------------------------------
# TODO 3: rotation_risk_report
#
# `secrets` is the list of secret dicts. `max_days` (default 90) is the
# rotation-age threshold.
#
# Return the list of secrets that are "at risk," where a secret is at risk
# if ANY of the following is true:
#   - secret["leaked"] is True
#   - secret["last_rotated_days_ago"] is None (never rotated at all)
#   - secret["last_rotated_days_ago"] > max_days
#
# Sort the result so that:
#   1. Leaked secrets come first (leaked=True before leaked=False)
#   2. Within each group, sort by "days since rotation" descending --
#      treat "never rotated" (None) as WORSE than any actual number, so it
#      sorts before e.g. 640 days.
#
# Hint: a sort key tuple of (0 if leaked else 1, -1 if days is None else
# -days) produces exactly this ordering, because -1 sorts before any more
# negative number... check that claim against your own test cases rather
# than trusting it blindly.
# ---------------------------------------------------------------------------
def rotation_risk_report(secrets, max_days=90):
    raise NotImplementedError("TODO 3: implement rotation_risk_report")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
