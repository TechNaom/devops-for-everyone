#!/usr/bin/env python3
"""
IAM Policy Blast-Radius Analyzer -- Session 9.1, Cloud Architecture
Fundamentals -- reference solution.

Takes a JSON description of an account's IAM roles and the resources they're
attached to and answers three questions:

  1. Which roles grant overly broad permissions (wildcard actions, wildcard
     resource scopes)?
  2. Which of those overly broad roles are attached to a resource that's
     publicly reachable -- the actual entry point an attacker would use?
  3. If ONE given resource is compromised, which OTHER resources become
     reachable through the role(s) attached to it -- transitively?

Run it:

    python blast_radius.py iam_landscape.json
    python blast_radius.py iam_landscape.json bastion-i-0a1
"""

import fnmatch
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def service_from_action(action):
    if action == "*":
        return "*"
    return action.split(":")[0]


def find_overbroad_grants(roles):
    findings = {}

    for role_name, role in roles.items():
        reasons = []
        seen = set()

        for permission in role.get("permissions", []):
            actions = permission.get("actions", [])
            resource_scope = permission.get("resources", [])

            for action in actions:
                if action == "*" and action not in seen:
                    seen.add(action)
                    reasons.append(
                        "permission grants action '*' -- every action on "
                        "every service, not just what this role needs"
                    )
                elif action.endswith(":*") and action not in seen:
                    seen.add(action)
                    service = action.split(":")[0]
                    reasons.append(
                        f"permission grants '{action}' -- every action "
                        f"within the '{service}' service, likely far more "
                        f"than this role needs"
                    )

            if "*" in resource_scope and "resources:*" not in seen:
                seen.add("resources:*")
                reasons.append(
                    "permission's resource scope is '*' -- applies to "
                    "every resource in the account, not just the ones "
                    "this role should touch"
                )

        if reasons:
            findings[role_name] = reasons

    return findings


def find_public_exposure(resources, roles, overbroad_grants):
    findings = []

    for rid, resource in resources.items():
        if not resource.get("publicly_reachable"):
            continue
        for role_name in resource.get("attached_roles", []):
            if role_name in overbroad_grants:
                findings.append({
                    "resource": rid,
                    "role": role_name,
                    "reasons": overbroad_grants[role_name],
                })

    return findings


def compute_blast_radius(start_id, resources, roles):
    visited = {start_id}
    frontier = [start_id]

    while frontier:
        current_id = frontier.pop()
        current = resources[current_id]

        for role_name in current.get("attached_roles", []):
            role = roles.get(role_name, {})
            for permission in role.get("permissions", []):
                actions = permission.get("actions", [])
                resource_scope = permission.get("resources", [])
                granted_services = {service_from_action(a) for a in actions}
                grants_every_service = "*" in granted_services

                for rid, resource in resources.items():
                    if rid in visited:
                        continue

                    scope_matches = "*" in resource_scope or any(
                        fnmatch.fnmatch(resource.get("arn", ""), pattern)
                        for pattern in resource_scope
                    )
                    if not scope_matches:
                        continue

                    service_matches = grants_every_service or resource.get("service") in granted_services
                    if not service_matches:
                        continue

                    visited.add(rid)
                    frontier.append(rid)

    visited.discard(start_id)
    return visited


# ---------------------------------------------------------------------------
# Reporting (identical to the exercise's given code)
# ---------------------------------------------------------------------------

def print_overbroad_report(overbroad_grants):
    print("1. Over-broad IAM grants")
    print("=========================")
    if not overbroad_grants:
        print("  (none found)")
    for role_name, reasons in overbroad_grants.items():
        print(f"  Role: {role_name}")
        for reason in reasons:
            print(f"    - {reason}")
    print()


def print_exposure_report(exposure_findings):
    print("2. Over-broad roles attached to publicly-reachable resources")
    print("===============================================================")
    if not exposure_findings:
        print("  (none found)")
    for finding in exposure_findings:
        print(f"  Resource: {finding['resource']}  <-- publicly reachable")
        print(f"    Role:    {finding['role']}")
        for reason in finding["reasons"]:
            print(f"      - {reason}")
    print()


def print_blast_radius_report(resource_id, reachable):
    print(f"3. Blast radius if '{resource_id}' is compromised")
    print("===================================================")
    if not reachable:
        print("  No other resources are reachable through this resource's roles.")
    else:
        for rid in sorted(reachable):
            print(f"  -> {rid}")
    print()


def main():
    if len(sys.argv) not in (2, 3):
        print("Usage: python blast_radius.py <iam_landscape.json> [resource_id]")
        return 1

    data = load_json(sys.argv[1])
    roles = data["roles"]
    resources = data["resources"]

    overbroad_grants = find_overbroad_grants(roles)
    print_overbroad_report(overbroad_grants)

    exposure_findings = find_public_exposure(resources, roles, overbroad_grants)
    print_exposure_report(exposure_findings)

    if len(sys.argv) == 3:
        resource_id = sys.argv[2]
        if resource_id not in resources:
            print(f"Unknown resource '{resource_id}'. Known resources: {', '.join(resources)}")
            return 1
        reachable = compute_blast_radius(resource_id, resources, roles)
        print_blast_radius_report(resource_id, reachable)
    else:
        public_ids = [rid for rid, r in resources.items() if r.get("publicly_reachable")]
        for rid in public_ids:
            reachable = compute_blast_radius(rid, resources, roles)
            print_blast_radius_report(rid, reachable)

    return 0


if __name__ == "__main__":
    sys.exit(main())
