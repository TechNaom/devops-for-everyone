#!/usr/bin/env python3
"""
Model Gateway Router -- Session 9.6, Week 9 Lab: Mini Build Day.

This is the week's synthesis build: one small tool that ties together a
model registry (9.4), a gateway routing/quota layer (9.5), and the
account/IAM boundary a minimal internal AI platform lives inside (9.1, 9.2)
into one runnable simulation -- registry lookup + gateway routing + quota
enforcement, end to end.

Takes:
  - `model_registry.json` -- registered model VERSIONS, each with a
    `name`, `version`, `eval_score`, `lineage` (the version it was trained
    or fine-tuned from), and `promotion_status` ("promoted", "staged", or
    "retired"). Only a `promoted` version is production-ready to serve
    real traffic -- this is 9.4's registry argument, made concrete.
  - `gateway_requests.json` -- simulated incoming requests, each naming a
    `team`, the `model` it wants served, and an `estimated_tokens` cost.
  - `team_quotas.json` -- each team's `token_quota` (the ceiling) and
    `tokens_used` (consumed so far this period).

For each request, in order:

    1. Look up the CURRENTLY PROMOTED version of the requested model in
       the registry. No promoted version registered at all -- a registry
       gap -- is an immediate, unconditional rejection; there is nothing
       to route to, regardless of the team's quota standing.
    2. Check the requesting team's quota. Not enough headroom for this
       request's estimated tokens is a rejection too, whether or not a
       promoted model exists.
    3. If both checks pass, ROUTE the request: log which model version
       actually served it, and update the team's running `tokens_used`
       total -- because a router that decides to serve a request but
       never records the cost against the team's quota isn't actually
       enforcing anything, it's just printing a decision.

...and writes an updated `team_quotas.next.json` (the running quota
ledger after every request in this batch) plus a `routing_log.json`
(one entry per request, ROUTED or REJECTED, with a reason) -- because a
gateway's real output is the routing decisions and the updated quota
state, not just a printed verdict.

Run it:

    python model_gateway_router.py model_registry.json gateway_requests.json team_quotas.json
    python model_gateway_router.py model_registry.json gateway_requests.json team_quotas.json --log-out log.json --quotas-out quotas.json
"""

import argparse
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: find_promoted_model
#
# `registry` is the full loaded model_registry.json dict -- it has one key,
# "models", a list of version entries. Each entry has "name", "version",
# "eval_score", "lineage", and "promotion_status".
#
# Find and return the entry dict whose "name" equals `model_name` AND whose
# "promotion_status" equals "promoted". Return None if no such entry exists
# -- either because the model name isn't registered at all, or because
# every version of it is "staged" or "retired" and none has actually been
# promoted yet.
#
# This is 9.4's core registry argument made concrete: a model existing in
# the registry is not the same claim as a model being safe to serve. Don't
# just return the first entry matching `model_name` regardless of its
# promotion_status -- that would silently route traffic to a staged or
# retired version, which is exactly the "done technically" trap this
# session's Part 3 is built around.
# ---------------------------------------------------------------------------
def find_promoted_model(registry, model_name):
    raise NotImplementedError("TODO 1: implement find_promoted_model")


# ---------------------------------------------------------------------------
# TODO 2: check_team_quota
#
# `team_quotas` is the full loaded team_quotas.json dict, keyed by team
# name, each value a dict with "token_quota" and "tokens_used".
#
# Return a tuple: (allowed, remaining, reason)
#   - allowed: bool
#   - remaining: int -- tokens left in the team's quota BEFORE this request
#     is applied
#   - reason: str -- a human-readable explanation of the verdict
#
# Logic, in this order:
#   1. If `team_name` is not a key in `team_quotas`: return
#      (False, 0, f"no quota configured for team '{team_name}' -- refusing "
#      f"to route without a known quota"). An unknown team is NOT the same
#      as an unlimited-quota team -- fail closed.
#   2. Otherwise, compute remaining = token_quota - tokens_used for that
#      team.
#   3. If `estimated_tokens` > remaining: return
#      (False, remaining, f"quota exceeded: request needs {estimated_tokens} "
#      f"tokens, team '{team_name}' has {remaining} remaining "
#      f"({tokens_used}/{token_quota} used)").
#   4. Otherwise: return
#      (True, remaining, f"quota OK: {remaining} tokens remaining before "
#      f"this request").
# ---------------------------------------------------------------------------
def check_team_quota(team_quotas, team_name, estimated_tokens):
    raise NotImplementedError("TODO 2: implement check_team_quota")


# ---------------------------------------------------------------------------
# TODO 3: route_request
#
# `request` has "request_id", "team", "model", "estimated_tokens".
# `registry` and `team_quotas` are the full loaded dicts described above.
#
# Return a decision dict:
#     {
#       "request_id": ..., "team": ..., "model": ...,
#       "status": "ROUTED" or "REJECTED",
#       "served_version": the promoted version string, or None,
#       "reason": str,
#     }
#
# Logic, IN THIS ORDER:
#   1. Call find_promoted_model(registry, request["model"]). If it returns
#      None, return a REJECTED decision immediately with:
#      "served_version": None, "reason":
#      f"no promoted version registered for model '{model_name}' -- the "
#      f"registry has no production-ready version to serve this request "
#      f"against"
#      Do NOT check quota at all in this case -- there's nothing to route
#      to, so the team's quota standing is irrelevant.
#   2. Only once a promoted model is confirmed to exist, call
#      check_team_quota(team_quotas, request["team"], request["estimated_tokens"]).
#      If not allowed, return a REJECTED decision with "served_version": None
#      and "reason" set to whatever check_team_quota's reason was.
#   3. If both checks passed: MUTATE team_quotas IN PLACE -- increment
#      team_quotas[team_name]["tokens_used"] by request["estimated_tokens"].
#      This is the detail that's easy to skip and is the actual point of
#      the exercise: a router that decides to serve a request but never
#      records the cost against the team's quota isn't actually enforcing
#      anything for the NEXT request in the batch. Then return a ROUTED
#      decision with "served_version" set to the promoted entry's
#      "version", and "reason":
#      f"routed to {model_name} {version} (eval_score={eval_score}); "
#      f"{quota_reason}"
#      (where quota_reason is the reason string check_team_quota returned).
# ---------------------------------------------------------------------------
def route_request(request, registry, team_quotas):
    raise NotImplementedError("TODO 3: implement route_request")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(decisions, team_quotas):
    print("Model Gateway Routing Report")
    print("=============================")
    for decision in decisions:
        print(f"[{decision['request_id']}] team={decision['team']} model={decision['model']}")
        print(f"  Decision: {decision['status']}", end="")
        if decision["served_version"]:
            print(f" -> served by {decision['model']} {decision['served_version']}")
        else:
            print()
        print(f"  Reason: {decision['reason']}")
        print()

    routed = sum(1 for d in decisions if d["status"] == "ROUTED")
    rejected = sum(1 for d in decisions if d["status"] == "REJECTED")
    print(f"Summary: {routed} routed, {rejected} rejected (of {len(decisions)} total)")
    print()
    print("Team quotas after this batch:")
    for team, quota in team_quotas.items():
        remaining = quota["token_quota"] - quota["tokens_used"]
        print(f"  {team}: {quota['tokens_used']}/{quota['token_quota']} used, {remaining} remaining")


def main():
    parser = argparse.ArgumentParser(
        description="Route simulated gateway requests against a model registry and team quotas."
    )
    parser.add_argument("model_registry", help="path to model_registry.json")
    parser.add_argument("gateway_requests", help="path to gateway_requests.json")
    parser.add_argument("team_quotas", help="path to team_quotas.json")
    parser.add_argument(
        "--log-out",
        default="routing_log.json",
        help="where to write the per-request routing log (default: routing_log.json)",
    )
    parser.add_argument(
        "--quotas-out",
        default="team_quotas.next.json",
        help="where to write the updated team quotas (default: team_quotas.next.json, "
             "so the original input is never silently overwritten)",
    )
    args = parser.parse_args()

    registry = load_json(args.model_registry)
    requests = load_json(args.gateway_requests)
    team_quotas = load_json(args.team_quotas)

    decisions = []
    for request in requests:
        decision = route_request(request, registry, team_quotas)
        decisions.append(decision)

    print_report(decisions, team_quotas)

    with open(args.log_out, "w", encoding="utf-8") as f:
        json.dump(decisions, f, indent=2)
        f.write("\n")
    with open(args.quotas_out, "w", encoding="utf-8") as f:
        json.dump(team_quotas, f, indent=2)
        f.write("\n")

    print(f"\nWrote routing log to {args.log_out}")
    print(f"Wrote updated team quotas to {args.quotas_out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
