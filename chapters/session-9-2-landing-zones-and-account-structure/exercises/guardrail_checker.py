#!/usr/bin/env python3
"""
Account-Vending Guardrail Checker -- Session 9.2, Landing Zones & Account
Structure.

Takes an `org_structure.json` (which OU each account belongs to, and each
OU's required guardrails) and an `account_configs.json` (each account's
actual settings) and reports:

  1. Every account that violates its OU's required guardrails.
  2. Every "shadow" account -- one present in account_configs.json but not
     placed in any OU at all, meaning it was never vetted by the landing
     zone's account-vending process.

This is the account-structure equivalent of Session 7.1's drift detector:
that script compared declared infrastructure against observed infrastructure
for one team's resources. This script compares each OU's DECLARED guardrail
requirements against each account's OBSERVED configuration -- one layer up,
at the account-boundary level.

Run it:

    python guardrail_checker.py org_structure.json account_configs.json

Example:

    python guardrail_checker.py org_structure.json account_configs.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: find_shadow_accounts
#
# `org_structure` is the loaded org_structure.json dict -- it has an
# "accounts" key mapping account name -> OU name for every account the
# landing zone knows about.
# `account_configs` is the loaded account_configs.json dict -- it has one
# key per account that actually exists, mapping account name -> its config.
#
# Return a sorted list of account names that appear in `account_configs`
# but do NOT appear in `org_structure["accounts"]` at all -- these are
# "shadow" accounts: they exist, but were never placed in any OU, meaning
# they were never vetted by the landing zone's account-vending process and
# never had any guardrail requirement applied to them in the first place.
#
# Hint: this is a set difference between account_configs.keys() and
# org_structure["accounts"].keys().
# ---------------------------------------------------------------------------
def find_shadow_accounts(org_structure, account_configs):
    raise NotImplementedError("TODO 1: implement find_shadow_accounts")


# ---------------------------------------------------------------------------
# TODO 2: check_account_guardrails
#
# `account_name` is one account's name (a string).
# `org_structure` is the loaded org_structure.json dict.
# `account_configs` is the loaded account_configs.json dict.
#
# Look up which OU `account_name` belongs to (org_structure["accounts"]),
# then look up that OU's required guardrails
# (org_structure["organizational_units"][ou_name]["required_guardrails"]).
#
# Return a list of reason strings -- one per required guardrail that this
# account's actual config (account_configs[account_name]) fails to satisfy.
# A guardrail fails if it's required as True but the account's config is
# missing that key entirely, or has it set to False.
#
# Reason string format:
#   f"missing or disabled required guardrail '{guardrail_name}' (OU '{ou_name}' requires it)"
#
# Return an empty list if the account satisfies every guardrail its OU
# requires. Assume `account_name` is guaranteed to be present in both
# org_structure["accounts"] and account_configs -- this function is never
# called on a shadow account.
#
# Hint: iterate over the OU's required_guardrails dict, and for each
# guardrail name required as True, check
# account_configs[account_name].get(guardrail_name, False).
# ---------------------------------------------------------------------------
def check_account_guardrails(account_name, org_structure, account_configs):
    raise NotImplementedError("TODO 2: implement check_account_guardrails")


# ---------------------------------------------------------------------------
# TODO 3: build_compliance_report
#
# Combine the two functions above into one full report.
#
# Return a dict with exactly these two keys:
#   "violations"      -> a dict mapping account_name -> list of reason
#                         strings, ONLY for accounts that have at least one
#                         violation (accounts with zero violations should
#                         not appear as a key at all).
#   "shadow_accounts"  -> the list returned by find_shadow_accounts.
#
# Logic:
#   1. Call find_shadow_accounts to get the shadow account list.
#   2. For every account name in org_structure["accounts"] (i.e. every
#      account that IS known to the landing zone -- shadow accounts have
#      no OU, so they can't be guardrail-checked at all), call
#      check_account_guardrails. If it returns any reasons, add an entry
#      to the "violations" dict for that account.
#   3. Return the combined report.
# ---------------------------------------------------------------------------
def build_compliance_report(org_structure, account_configs):
    raise NotImplementedError("TODO 3: implement build_compliance_report")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) != 3:
        print("Usage: python guardrail_checker.py <org_structure.json> <account_configs.json>")
        return 1

    org_structure = load_json(sys.argv[1])
    account_configs = load_json(sys.argv[2])

    report = build_compliance_report(org_structure, account_configs)

    total_known_accounts = len(org_structure["accounts"])
    total_violating = len(report["violations"])
    total_shadow = len(report["shadow_accounts"])

    print("Landing Zone Guardrail Compliance Report")
    print("=========================================")
    print(f"Accounts known to the landing zone: {total_known_accounts}")
    print(f"Accounts with guardrail violations: {total_violating}")
    print(f"Shadow accounts (never vetted):     {total_shadow}")

    if report["violations"]:
        print("\nGuardrail Violations:")
        for account_name in sorted(report["violations"]):
            ou_name = org_structure["accounts"][account_name]
            print(f"  [{account_name}] (OU: {ou_name})")
            for reason in report["violations"][account_name]:
                print(f"    - {reason}")
    else:
        print("\nGuardrail Violations: none -- every known account satisfies its OU's guardrails.")

    if report["shadow_accounts"]:
        print("\nShadow Accounts (exist, but never placed in any OU):")
        for account_name in report["shadow_accounts"]:
            print(f"  [{account_name}] -- not vetted by account vending at all")
    else:
        print("\nShadow Accounts: none -- every account that exists is known to the landing zone.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
