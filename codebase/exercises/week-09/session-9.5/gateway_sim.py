#!/usr/bin/env python3
"""
LLM Gateway Simulator -- Session 9.5, The LLM Gateway / Routing Layer.

Takes a sequence of simulated incoming requests (`requests.json` -- each
with a team name, an estimated token count, and a routing-priority tag:
"cost" or "capability") and a per-team/per-priority policy
(`team_quotas.json` -- per-team token budget for a time window, and
per-priority-tag model routing rules), and simulates what a real LLM
gateway would do with each request, in order:

  1. Route it to the correct model for its priority tag.
  2. Check it against an exact-match cache -- an identical prompt seen
     earlier in the sequence is served from cache and never touches the
     team's quota.
  3. If it's not a cache hit, check the team's cumulative token usage
     against its quota, and reject anything that would exceed it.

This is the same shape as Part 4's worked scenario in the lesson: nothing
here talks to a real provider, but the quota-enforcement logic is exactly
what stops one team's runaway usage from being invisible until it becomes
everyone's problem.

Run it:

    python gateway_sim.py requests.json team_quotas.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: route_request
#
# `request` is one request dict (has "priority" among other fields).
# `routing_rules` is the team_quotas.json "routing_rules" dict, mapping a
# priority tag ("cost", "capability", ...) to a model name string.
#
# Return the model name string this request should be routed to.
#
# If `request["priority"]` isn't a key in `routing_rules` at all, raise:
#   ValueError(f"no routing rule for priority '{priority}'")
#
# Hint: this is a single dictionary lookup, with an error case to handle.
# ---------------------------------------------------------------------------
def route_request(request, routing_rules):
    raise NotImplementedError("TODO 1: implement route_request")


# ---------------------------------------------------------------------------
# TODO 2: check_quota
#
# `team` is the team name string. `tokens_requested` is how many tokens
# this specific request is estimated to cost. `team_usage` is a dict
# mapping team name -> tokens already consumed so far in this run (build
# it up in main() -- do NOT mutate it here). `team_budgets` is the
# team_quotas.json "teams" dict, mapping team name -> {"token_budget": N}.
#
# Return True if adding tokens_requested to this team's current usage
# would stay AT OR UNDER its token_budget. Return False if it would
# exceed the budget.
#
# Use team_usage.get(team, 0) as the team's current usage (0 if the team
# hasn't made any successful request yet).
#
# Hint: this function only answers "would this be allowed?" -- it does
# NOT update team_usage. That update happens in main(), only when this
# function returns True.
# ---------------------------------------------------------------------------
def check_quota(team, tokens_requested, team_usage, team_budgets):
    raise NotImplementedError("TODO 2: implement check_quota")


# ---------------------------------------------------------------------------
# TODO 3: is_cache_hit
#
# `prompt` is the request's prompt text. `seen_prompts` is a set of exact
# prompt strings already served successfully earlier in this run.
#
# Return True if `prompt` is already in `seen_prompts` (an exact-match
# cache hit). Return False otherwise.
#
# Hint: this is a one-line set membership check. Like check_quota, this
# function does NOT mutate seen_prompts -- main() adds to it after a
# request is successfully routed (not on a cache hit, and not on a
# quota-exceeded rejection, since neither of those produced a fresh
# answer worth caching).
# ---------------------------------------------------------------------------
def is_cache_hit(prompt, seen_prompts):
    raise NotImplementedError("TODO 3: implement is_cache_hit")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) != 3:
        print("Usage: python gateway_sim.py <requests.json> <team_quotas.json>")
        return 1

    requests = load_json(sys.argv[1])
    policy = load_json(sys.argv[2])
    routing_rules = policy["routing_rules"]
    team_budgets = policy["teams"]

    team_usage = {}
    seen_prompts = set()
    cache_hits = 0
    rejections = 0

    print("LLM Gateway Simulation")
    print("=======================")

    for req in requests:
        team = req["team"]
        tokens = req["estimated_tokens"]
        prompt = req["prompt"]

        if is_cache_hit(prompt, seen_prompts):
            cache_hits += 1
            print(f"[{req['id']}] team={team:<9} CACHE HIT   -- prompt served from cache, 0 tokens billed, quota untouched")
            continue

        model = route_request(req, routing_rules)
        allowed = check_quota(team, tokens, team_usage, team_budgets)

        if allowed:
            team_usage[team] = team_usage.get(team, 0) + tokens
            seen_prompts.add(prompt)
            budget = team_budgets[team]["token_budget"]
            print(f"[{req['id']}] team={team:<9} ROUTED      -- model={model:<20} tokens={tokens:<5} "
                  f"usage={team_usage[team]}/{budget}")
        else:
            rejections += 1
            budget = team_budgets[team]["token_budget"]
            used = team_usage.get(team, 0)
            print(f"[{req['id']}] team={team:<9} REJECTED    -- model={model:<20} tokens={tokens:<5} "
                  f"would exceed quota ({used}+{tokens} > {budget})")

    total = len(requests)
    print("\nQuota status per team")
    print("----------------------")
    for team, info in team_budgets.items():
        used = team_usage.get(team, 0)
        budget = info["token_budget"]
        pct = (used / budget * 100) if budget else 0.0
        print(f"  {team:<9} {used}/{budget} tokens ({pct:.0f}%)")

    print("\nCache summary")
    print("--------------")
    hit_rate = (cache_hits / total * 100) if total else 0.0
    print(f"  {cache_hits}/{total} requests served from cache ({hit_rate:.0f}% hit rate)")
    print(f"  {rejections}/{total} requests rejected for exceeding quota")

    return 0


if __name__ == "__main__":
    sys.exit(main())
