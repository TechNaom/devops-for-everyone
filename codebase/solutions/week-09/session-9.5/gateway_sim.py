#!/usr/bin/env python3
"""
LLM Gateway Simulator -- Session 9.5, The LLM Gateway / Routing Layer -- reference solution.

Takes a sequence of simulated incoming requests (`requests.json`) and a
per-team/per-priority policy (`team_quotas.json`) and simulates, in order,
what a real LLM gateway would do with each request: route it to the
correct model, check it against an exact-match cache, and -- if it's not
a cache hit -- check it against the team's cumulative token quota.

Run it:

    python gateway_sim.py requests.json team_quotas.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def route_request(request, routing_rules):
    priority = request["priority"]
    if priority not in routing_rules:
        raise ValueError(f"no routing rule for priority '{priority}'")
    return routing_rules[priority]


def check_quota(team, tokens_requested, team_usage, team_budgets):
    current_usage = team_usage.get(team, 0)
    budget = team_budgets[team]["token_budget"]
    return (current_usage + tokens_requested) <= budget


def is_cache_hit(prompt, seen_prompts):
    return prompt in seen_prompts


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
