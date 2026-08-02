#!/usr/bin/env python3
"""
IAM Policy Blast-Radius Analyzer -- Session 9.1, Cloud Architecture Fundamentals.

Takes a JSON description of an account's IAM roles and the resources they're
attached to (`iam_landscape.json`) and answers three questions no network
diagram can answer on its own:

  1. Which roles grant overly broad permissions (wildcard actions, wildcard
     resource scopes)?
  2. Which of those overly broad roles are attached to a resource that's
     publicly reachable -- the actual entry point an attacker would use?
  3. If ONE given resource is compromised, which OTHER resources become
     reachable through the role(s) attached to it -- transitively, if a
     newly-reachable resource has its own attached roles that open up
     further access?

This is the substrate everything else in Week 9 sits on: a perfectly
isolated network (private subnets, no public IPs, strict security groups)
does not save you if the one thing an attacker can reach has a role
attached that can read every S3 bucket in the account. Network isolation
and IAM are not substitutes for each other -- this script only reasons
about the IAM side, on purpose, so the gap is impossible to miss.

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
    # "s3:*" -> "s3" ; "*" -> "*" (matches every service)
    if action == "*":
        return "*"
    return action.split(":")[0]


# ---------------------------------------------------------------------------
# TODO 1: find_overbroad_grants
#
# `roles` is the loaded "roles" dict from iam_landscape.json. Each role has
# a "permissions" list, and each permission is a dict with "actions" (list
# of strings) and "resources" (list of strings).
#
# Return a dict: { role_name: [reason strings] } -- only include role names
# that have at least one reason (skip roles with an empty reason list
# entirely, don't include them with `[]`).
#
# For EACH permission block in EACH role, check:
#   - A "full wildcard" action: any action in the list is exactly "*".
#     Reason: f"permission grants action '*' -- every action on every
#     service, not just what this role needs"
#   - A "service wildcard" action: any action ends with ":*" (e.g. "s3:*",
#     "ec2:*") -- this grants every action within one whole service.
#     Reason: f"permission grants '{action}' -- every action within the "
#     f"'{service}' service, likely far more than this role needs"
#     (service = the part before the colon)
#   - A wildcard resource scope: "*" appears anywhere in the permission's
#     "resources" list.
#     Reason: f"permission's resource scope is '*' -- applies to every "
#     f"resource in the account, not just the ones this role should touch"
#
# A single permission block can trigger more than one reason (e.g. "s3:*"
# on resources ["*"] triggers both the service-wildcard-action reason AND
# the wildcard-resource reason). Don't double-count the exact same action
# string twice within one permission block.
# ---------------------------------------------------------------------------
def find_overbroad_grants(roles):
    raise NotImplementedError("TODO 1: implement find_overbroad_grants")


# ---------------------------------------------------------------------------
# TODO 2: find_public_exposure
#
# `resources` is the loaded "resources" dict. `roles` is the loaded "roles"
# dict. `overbroad_grants` is the dict returned by find_overbroad_grants
# (role_name -> list of reason strings; only roles with at least one issue
# appear as keys).
#
# Return a list of dicts, one per (publicly-reachable resource, overbroad
# role attached to it) pair:
#   {"resource": resource_id, "role": role_name, "reasons": [...]}
#
# Logic:
#   - Only consider resources where resources[rid]["publicly_reachable"]
#     is True.
#   - For each role name in that resource's "attached_roles", check if it's
#     a key in overbroad_grants. If so, add one entry to the result list
#     with that role's reasons.
#   - A publicly-reachable resource with no overbroad roles attached
#     contributes nothing to the result.
#   - Order doesn't matter, but iterate resources in the order they appear
#     in the dict for deterministic output (Python dicts preserve insertion
#     order, so a plain `for rid in resources:` loop is enough).
# ---------------------------------------------------------------------------
def find_public_exposure(resources, roles, overbroad_grants):
    raise NotImplementedError("TODO 2: implement find_public_exposure")


# ---------------------------------------------------------------------------
# TODO 3: compute_blast_radius
#
# `start_id` is the resource ID that's been compromised. `resources` and
# `roles` are the full loaded dicts.
#
# Return a set of resource IDs (NOT including start_id itself) that become
# reachable from the compromise -- transitively.
#
# This is a breadth-first graph search. Start with a "visited" set
# containing just start_id, and a frontier list containing just start_id.
# While the frontier isn't empty, pop a resource off it and, for each role
# attached to that resource, check every permission block in that role:
#
#   - Figure out which services the permission's actions grant access to
#     (use service_from_action on each action -- if any of them is "*",
#     treat it as matching EVERY resource's service).
#   - For every OTHER resource in `resources` not already in `visited`:
#       - Does the permission's resource scope allow it? Either the scope
#         contains "*" (matches everything), OR the resource's "arn" field
#         matches one of the scope's ARN patterns via fnmatch.fnmatch(arn,
#         pattern).
#       - AND does the resource's "service" field match one of the granted
#         services (or was "*" granted)?
#       - If both are true, that resource is newly reachable: add it to
#         `visited` AND to the frontier (so its own roles get explored
#         too -- that's the "transitively" part).
#
# When the frontier is empty, return visited - {start_id}.
#
# Hint: import fnmatch is already done for you at the top of this file.
# ---------------------------------------------------------------------------
def compute_blast_radius(start_id, resources, roles):
    raise NotImplementedError("TODO 3: implement compute_blast_radius")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
        # No resource given -- report blast radius for every publicly
        # reachable resource, since those are the realistic entry points.
        public_ids = [rid for rid, r in resources.items() if r.get("publicly_reachable")]
        for rid in public_ids:
            reachable = compute_blast_radius(rid, resources, roles)
            print_blast_radius_report(rid, reachable)

    return 0


if __name__ == "__main__":
    sys.exit(main())
