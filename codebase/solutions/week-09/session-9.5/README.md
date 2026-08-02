# Solution: LLM Gateway Simulator

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `route_request(request, routing_rules)` | The model name string for this request's priority tag | A single dictionary lookup on `request["priority"]` against `routing_rules`, raising `ValueError` if the priority tag has no routing rule at all. |
| `check_quota(team, tokens_requested, team_usage, team_budgets)` | `True`/`False` — would this request fit within the team's remaining budget? | Reads the team's current usage (`0` if the team hasn't spent anything yet), adds the requested tokens, and compares against `team_budgets[team]["token_budget"]`. Does not mutate anything — `main()` only commits the usage increase when this returns `True`. |
| `is_cache_hit(prompt, seen_prompts)` | `True`/`False` — has this exact prompt been served before in this run? | A single set-membership check. `main()` adds a prompt to `seen_prompts` only after a request is successfully routed and allowed — never on a cache hit (nothing new happened) and never on a rejection (no real answer was produced to cache). |

## Sample input / output

Given this repo's `requests.json` (ten requests across three teams, three of
them exact repeats of an earlier prompt) and `team_quotas.json` (three
team budgets, two routing rules), the simulation produces:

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

## Why each decision comes out the way it does

- **`r1`, `r2` (search) — both `ROUTED`.** Neither request has been seen
  before, so both miss the cache. `r1` is tagged `"cost"` and routes to
  `gpt-mini-cheap`; `r2` is tagged `"capability"` and routes to
  `frontier-model-large` — the same routing-rules dictionary, two different
  outcomes purely based on what each request said it needed, exactly the
  lesson's "live infrastructure" argument.
- **`r3` (search) — `CACHE HIT`.** Identical prompt text to `r1`. It never
  reaches `route_request` or `check_quota` at all — the simulation serves it
  from the cache and search's usage stays exactly where `r1` and `r2` left
  it.
- **`r4`, `r5` (growth) — both `ROUTED`,** bringing growth to 2,800/5,000.
- **`r6` (growth) — `CACHE HIT`,** identical to `r4`. Growth's usage doesn't
  move.
- **`r7` (growth) — `REJECTED`.** This is the quota-exceeded case: growth is
  already at 2,800/5,000, and this request's 2,600 tokens would push it to
  5,400 — over budget. `check_quota` returns `False`, `main()` never adds
  the tokens to `team_usage`, and growth's usage stays at 2,800 for every
  request after this one. This is the lesson's Part 4 scenario in
  miniature: the gateway catches an over-budget request *before* it would
  have gone anywhere, instead of usage silently climbing past what anyone
  planned for.
- **`r8` (search) — `ROUTED`,** bringing search to 2,600/3,000.
- **`r9` (platform) — `ROUTED`,** platform's only request, well within its
  2,000-token budget at 900.
- **`r10` (search) — `CACHE HIT`,** identical to `r1` (and `r3`) — the third
  cache hit of the run, and the reason search's final usage (2,600) is
  meaningfully less than four independently-billed search requests would
  have cost.

Three of ten requests are cache hits (30% hit rate), and exactly one request
is rejected for exceeding its team's quota — the two outcomes this exercise
was built to demonstrate concretely, not just describe.

## Verifying this script and its data

```
python -m py_compile gateway_sim.py
python gateway_sim.py requests.json team_quotas.json
python -c "import json; json.load(open('requests.json')); json.load(open('team_quotas.json'))"
```

Both commands were run against this solution to produce the output above
verbatim.
