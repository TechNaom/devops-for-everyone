#!/usr/bin/env python3
"""
Account-Vending Guardrail Checker -- Session 9.2, Landing Zones & Account
Structure -- reference solution.

Takes an `org_structure.json` (which OU each account belongs to, and each
OU's required guardrails) and an `account_configs.json` (each account's
actual settings) and reports every account violating its OU's required
guardrails, plus every "shadow" account -- one that exists but was never
placed in any OU at all.

Run it:

    python guardrail_checker.py org_structure.json account_configs.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_shadow_accounts(org_structure, account_configs):
    known_accounts = set(org_structure["accounts"].keys())
    existing_accounts = set(account_configs.keys())
    return sorted(existing_accounts - known_accounts)


def check_account_guardrails(account_name, org_structure, account_configs):
    reasons = []

    ou_name = org_structure["accounts"][account_name]
    required_guardrails = org_structure["organizational_units"][ou_name]["required_guardrails"]
    actual_config = account_configs[account_name]

    for guardrail_name, is_required in required_guardrails.items():
        if not is_required:
            continue
        if not actual_config.get(guardrail_name, False):
            reasons.append(
                f"missing or disabled required guardrail '{guardrail_name}' "
                f"(OU '{ou_name}' requires it)"
            )

    return reasons


def build_compliance_report(org_structure, account_configs):
    shadow_accounts = find_shadow_accounts(org_structure, account_configs)

    violations = {}
    for account_name in org_structure["accounts"]:
        reasons = check_account_guardrails(account_name, org_structure, account_configs)
        if reasons:
            violations[account_name] = reasons

    return {
        "violations": violations,
        "shadow_accounts": shadow_accounts,
    }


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
