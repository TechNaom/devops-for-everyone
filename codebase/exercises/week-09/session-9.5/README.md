# Exercise: LLM Gateway Simulator

**Session:** 9.5 — The LLM Gateway / Routing Layer
**Format:** Self-paced, stdlib-only Python — no real LLM provider or API key needed.

## The idea

This chapter's whole point is that an LLM gateway centralizes three things every
application would otherwise reimplement (or skip) on its own: **routing**
each request to the right model, **caching** repeated prompts so they don't
cost a fresh provider call, and **quota enforcement** so one team's runaway
usage can't silently blow past a shared budget. This exercise has you build
a small simulation of that gateway's core decision logic — no real provider,
no network calls, just the same routing/caching/quota decisions a real
gateway makes on every request, run against a fixed sequence of simulated
requests.

## Files

- `requests.json` — ten simulated incoming requests, in order, each with a
  team name, a prompt, an estimated token count, and a routing-priority tag
  (`"cost"` or `"capability"`). Three of the ten repeat an earlier prompt
  exactly.
- `team_quotas.json` — per-team token budgets for the simulated time window,
  plus the routing rules mapping each priority tag to a model name.
- `gateway_sim.py` — the script you'll complete. It loads both files, runs
  the simulation over every request in order, and prints a full report.
  Three `TODO` functions are left for you to fill in; loading, the request
  loop, and report printing are done for you.

## Your task

Open `gateway_sim.py` and complete the three `TODO` functions:

1. `route_request(request, routing_rules)` — return the model name this
   request's priority tag routes to (raise `ValueError` if the priority
   isn't in the routing rules at all).
2. `check_quota(team, tokens_requested, team_usage, team_budgets)` — return
   `True` if adding this request's tokens to the team's current usage would
   stay at or under its budget, `False` otherwise. This function only
   answers the question — it does not mutate `team_usage` itself.
3. `is_cache_hit(prompt, seen_prompts)` — return `True` if this exact
   prompt string has already been served successfully earlier in the run.

Once all three are implemented, running:

```
python gateway_sim.py requests.json team_quotas.json
```

should print a full routing/caching/quota decision for every request, then
a per-team quota summary and a cache-hit-rate summary.

## Sample output (from the reference solution)

```
$ python gateway_sim.py requests.json team_quotas.json
LLM Gateway Simulation
=======================
[r1] team=search    ROUTED      -- model=gpt-mini-cheap       tokens=800   usage=800/3000
[r2] team=search    ROUTED      -- model=frontier-model-large tokens=1500  usage=2300/3000
[r3] team=search    CACHE HIT   -- prompt served from cache, 0 tokens billed, quota untouched
[r4] team=growth    ROUTED      -- model=gpt-mini-cheap       tokens=600   usage=600/5000
[r5] team=growth    ROUTED      -- model=frontier-model-large tokens=2200  usage=2800/5000
[r6] team=growth    CACHE HIT   -- prompt served from cache, 0 tokens billed, quota untouched
[r7] team=growth    REJECTED    -- model=frontier-model-large tokens=2600  would exceed quota (2800+2600 > 5000)
[r8] team=search    ROUTED      -- model=gpt-mini-cheap       tokens=300   usage=2600/3000
[r9] team=platform  ROUTED      -- model=frontier-model-large tokens=900   usage=900/2000
[r10] team=search    CACHE HIT   -- prompt served from cache, 0 tokens billed, quota untouched

Quota status per team
----------------------
  search    2600/3000 tokens (87%)
  growth    2800/5000 tokens (56%)
  platform  900/2000 tokens (45%)

Cache summary
--------------
  3/10 requests served from cache (30% hit rate)
  1/10 requests rejected for exceeding quota
```

Notice `r7` (growth, an urgent "capability" request for 2,600 tokens)
gets **REJECTED** — growth had already used 2,800 of its 5,000-token budget
on `r4` and `r5`, and 2,800 + 2,600 = 5,400 would blow past the budget. This
is exactly the lesson's Part 4 argument in miniature: the gateway catches
this before any provider call happens, instead of growth's usage silently
climbing past what anyone budgeted for. Notice also that `r3`, `r6`, and
`r10` are exact repeats of `r1`, `r4`, and `r1` again — all three are served
from cache and never touch a team's quota at all, which is why `search`'s
final usage (2,600) is well under what four "routed" search requests would
have cost if none of them had been cached.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-09/session-9.5/`](../../solutions/week-09/session-9.5/)
— run the reference `gateway_sim.py` against the same two files and confirm
your output matches exactly.

## Verifying it actually runs

```
python -m py_compile gateway_sim.py
python gateway_sim.py requests.json team_quotas.json
```

The first command should produce no output (syntactically valid). The
second should print the full report above once your three `TODO`s are
implemented — no stack traces.
