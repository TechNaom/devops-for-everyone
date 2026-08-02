# Exercise: `model_gateway_router.py` — A Minimal Internal AI Platform, End to End

**Session 9.6 — Week 9 Lab: Mini Build Day**
**Format:** Fill in 3 TODO functions (stdlib only, no cloud/k8s/LLM API access required) — ~45–60 minutes
**Files provided here:** `model_gateway_router.py`, `model_registry.json`, `gateway_requests.json`, `team_quotas.json`

---

## Why this exercise

Every prior session this week built one layer of a minimal internal AI platform in isolation: a
vendor-agnostic mental model of compute, network, storage, and IAM (9.1); how real orgs structure
multi-account cloud environments and the boundary a workload actually lives inside (9.2); what an
internal developer platform is and why a paved road earns its keep by actually reducing what
engineers need to understand, not just renaming the complexity (9.3); the concrete building blocks
of an AI platform specifically — model registries, feature stores, vector-DB infrastructure (9.4);
and the LLM gateway/routing layer that routes, caches, and rate-limits calls organization-wide
(9.5). Today's build is the synthesis — one small tool that reconciles a registry lookup, a
gateway routing decision, and a quota enforcement check into one connected system, the way a real
minimal internal AI platform actually has to.

There's no `project/` folder for this session — this tool *is* the week's capstone, in the same
spirit as Session 8.6's `gitops_canary_controller.py` one week ago.

## What you're building

`model_gateway_router.py` reads three JSON files and decides what happens to each incoming
request:

- **`model_registry.json`** — registered model VERSIONS (9.4): `name`, `version`, `eval_score`,
  `lineage` (the version it was trained or fine-tuned from), and `promotion_status`
  (`"promoted"`, `"staged"`, or `"retired"`). Only a `promoted` version is production-ready to
  serve real traffic.
- **`gateway_requests.json`** — simulated incoming requests (9.5): each names a `team`, the
  `model` it wants served, and an `estimated_tokens` cost.
- **`team_quotas.json`** — each team's `token_quota` (the ceiling) and `tokens_used` (consumed so
  far this period) — the account/team boundary this minimal platform enforces (9.1, 9.2).

Your job is to fill in three functions:

1. **`find_promoted_model(registry, model_name)`** — find the currently `promoted` version of a
   model by name, or `None` if there isn't one. A model existing in the registry at all is *not*
   the same claim as it being safe to serve — a version that's merely `staged` doesn't count,
   however good its `eval_score` looks.
2. **`check_team_quota(team_quotas, team_name, estimated_tokens)`** — decide whether a team has
   enough remaining quota for a request, failing closed (not allowed) for a team with no quota
   entry at all rather than treating an unknown team as unlimited.
3. **`route_request(request, registry, team_quotas)`** — combine both checks, in order: check the
   registry FIRST (no promoted model means an immediate rejection, quota irrelevant), then check
   quota, and if both pass, ROUTE the request — which means actually updating
   `team_quotas[team_name]["tokens_used"]`, not just printing a decision.

Full docstrings for each TODO, including exact expected reason strings, are in the starter file
itself — read them closely before writing any code.

## The tasks

### Task 1 — Read all three input files before writing any code

Open `model_registry.json`, `gateway_requests.json`, and `team_quotas.json` side by side. Which
models have a `promoted` version, and which don't? For each request, does the requesting team have
enough quota headroom for its `estimated_tokens`? This is the same "read before you fix" discipline
Session 7.6 (and 8.6 after it) built — know what the files actually say before writing a check
against them.

### Task 2 — Implement `find_promoted_model`

The trap here is easy to fall into: it's tempting to just return the *first* entry matching
`model_name`, since most test data has one obvious "main" version per model. Don't — filter on
`promotion_status == "promoted"` specifically. `doc-summarizer` in this exercise's data has exactly
one registered version, and it's `staged`, not `promoted` — your function needs to return `None`
for it, not that staged entry.

### Task 3 — Implement `check_team_quota`

Follow the docstring's ordering: unknown team first (fail closed), then compute `remaining`, then
compare against `estimated_tokens`. `team-mobile` doesn't appear in `team_quotas.json` at all —
make sure your function handles that case explicitly rather than raising a `KeyError`.

### Task 4 — Implement `route_request`

The trickiest part is the ordering: check the registry before checking quota, not the other way
around, and don't check quota at all if there's no promoted model to route to. And remember to
actually mutate `team_quotas` on a successful route — a version of this function that computes the
right decision but never updates `tokens_used` will look correct on the first request in a batch
and silently under-enforce quota on every request after it.

### Task 5 — Run it and confirm your output matches the reference

```
python model_gateway_router.py model_registry.json gateway_requests.json team_quotas.json
```

You should see, in request order: `ROUTED` (req-001, team-checkout, served by `support-bot v3`),
`REJECTED` (req-002, team-search, quota exceeded), `REJECTED` (req-003, team-docs, no promoted
version for `doc-summarizer`), `ROUTED` (req-004, team-checkout again, quota now lower after
req-001), `REJECTED` (req-005, team-mobile, no quota configured). Compare your printed report and
the `routing_log.json` / `team_quotas.next.json` this run writes against
[`codebase/solutions/week-09/session-9.6/README.md`](../../../solutions/week-09/session-9.6/README.md),
which has the exact verified output.

## Debug the Reasoning

`doc-summarizer`'s one registered version has an `eval_score` of `0.86` — respectable, and higher
than nothing. And yet the correct decision for req-003 is `REJECTED`, not "route it anyway, the
score looks fine." Using this session's "done well vs. done technically" framing: what would a
"done technically" version of `find_promoted_model` do differently here, and why would it be wrong
even though it "passes" on every request that *does* have a promoted version? What's the actual
risk of routing traffic to a model version just because it's the only one registered?

## `genai-prompt-box` note

If you're working through this session's HTML exercise page, it includes a tailored prompt-box
exercise for asking an AI assistant to build a registry+gateway+quota router like this one — worth
doing after you've filled in all three TODOs by hand, to compare your own reasoning against what an
assistant produces.

## What "done" looks like

- All three TODO functions are implemented — no `NotImplementedError` left anywhere.
- Running the script against the provided files produces 2 `ROUTED` and 3 `REJECTED` decisions,
  matching the reference solution's documented output exactly.
- You can explain, in your own words, why `route_request` checks the registry before it checks
  quota, and what would go wrong (or at least be misleading) if it checked quota first.
- You can explain why `route_request` mutates `team_quotas` in place on a successful route, and
  what would silently break across a batch of requests if it didn't.

## Checking your work

Compare your filled-in file against the worked reference in
[`codebase/solutions/week-09/session-9.6/`](../../../solutions/week-09/session-9.6/), which
includes the fully implemented `model_gateway_router.py` plus a README documenting real, verified
output.

## Pro path

Extend `model_gateway_router.py` with one additional, genuinely useful check of your own design —
for instance, a per-request `max_tokens_per_request` ceiling independent of the team's overall
quota, or a rule that falls back to a different `promoted` model entirely if the requested one's
registry entry is missing a required field. Then write a short paragraph, from a platform-team
lead's seat, on which of this router's decisions (registry gap, quota rejection, successful route)
you'd trust to run fully automated in a real gateway versus which should surface a loud alert for a
human to look at — the same required-vs-advisory line Sessions 1.6 through 8.6 have each raised,
now applied to a live request-routing decision.
