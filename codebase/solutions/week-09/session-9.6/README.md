# Reference Solution: `model_gateway_router.py`

**Session 9.6 — Week 9 Lab: Mini Build Day**

Fully implemented, run and verified. This is the worked reference for the exercise in
[`codebase/exercises/week-09/session-9.6/`](../../../exercises/week-09/session-9.6/).

## What this is

One small, end-to-end simulation of Week 9's whole concept chain, in one runnable tool:

- **`model_registry.json`** — registered model VERSIONS (9.4), each with a `name`, `version`,
  `eval_score`, `lineage`, and `promotion_status` (`"promoted"`, `"staged"`, or `"retired"`). Only
  a `promoted` version is production-ready to serve real traffic.
- **`gateway_requests.json`** — simulated incoming requests (9.5): each names a requesting `team`,
  the `model` it wants served, and an `estimated_tokens` cost.
- **`team_quotas.json`** — each team's `token_quota` and `tokens_used` so far — the account/team
  boundary this minimal platform enforces (9.1, 9.2).
- **`model_gateway_router.py`** — reconciles all three: for each request, finds the currently
  promoted version of the requested model (`find_promoted_model`), checks the requesting team's
  quota (`check_team_quota`), and decides `ROUTED` or `REJECTED` (`route_request`) — then writes an
  updated `team_quotas.next.json` and a `routing_log.json`, because a real gateway's output is the
  routing decisions and the updated quota ledger, not a printed verdict nobody records.

No real cloud account, no real Kubernetes cluster, no real LLM API anywhere — everything here is
stdlib-only Python reasoning over three JSON files, the same constraint every other exercise in
this repo runs under.

## Running it

```
python model_gateway_router.py model_registry.json gateway_requests.json team_quotas.json
```

This writes the per-request decisions to `routing_log.json` and the updated quota ledger to
`team_quotas.next.json` by default (never overwrites either input file — pass `--log-out` /
`--quotas-out` to choose different destinations).

## Verified output

Actually run against this solution; output below is real, not hand-written.

```
python model_gateway_router.py model_registry.json gateway_requests.json team_quotas.json
```

```
Model Gateway Routing Report
=============================
[req-001] team=team-checkout model=support-bot
  Decision: ROUTED -> served by support-bot v3
  Reason: routed to support-bot v3 (eval_score=0.93); quota OK: 8000 tokens remaining before this request

[req-002] team=team-search model=support-bot
  Decision: REJECTED
  Reason: quota exceeded: request needs 800 tokens, team 'team-search' has 300 remaining (4700/5000 used)

[req-003] team=team-docs model=doc-summarizer
  Decision: REJECTED
  Reason: no promoted version registered for model 'doc-summarizer' -- the registry has no production-ready version to serve this request against

[req-004] team=team-checkout model=support-bot
  Decision: ROUTED -> served by support-bot v3
  Reason: routed to support-bot v3 (eval_score=0.93); quota OK: 6500 tokens remaining before this request

[req-005] team=team-mobile model=support-bot
  Decision: REJECTED
  Reason: no quota configured for team 'team-mobile' -- refusing to route without a known quota

Summary: 2 routed, 3 rejected (of 5 total)

Team quotas after this batch:
  team-checkout: 15500/20000 used, 4500 remaining
  team-search: 4700/5000 used, 300 remaining
  team-docs: 1000/8000 used, 7000 remaining

Wrote routing log to routing_log.json
Wrote updated team quotas to team_quotas.next.json
```

### What the three scenarios this data covers demonstrate

- **`req-001` / `req-004` — successful routes.** `support-bot` has a `promoted` version (`v3`,
  `eval_score=0.93`) — note `v4`, with a *higher* eval score of `0.95`, is only `staged` and is
  correctly never served, because a higher score doesn't make a version production-ready; only
  `promotion_status` does. `team-checkout` has quota headroom for both requests — notice the
  second request (`req-004`) sees `6500` remaining, not the original `8000`, because `req-001`'s
  `1500` tokens were already applied to the running total before `req-004` was evaluated.
- **`req-002` — quota-exceeded rejection.** `team-search` has only `300` tokens remaining
  (`4700`/`5000` used) but the request needs `800` — rejected, even though `support-bot` has a
  perfectly good promoted version to serve it. A promoted model doesn't override a team's quota.
- **`req-003` — registry gap.** `doc-summarizer` has exactly one registered version, and it's
  `staged`, not `promoted` — there is nothing production-ready to route this request to, so it's
  rejected regardless of `team-docs`'s quota standing (which had plenty of headroom).
- **`req-005` — unknown team.** `team-mobile` has no entry in `team_quotas.json` at all — treated
  as not allowed (fail closed), not as an unlimited-quota team.

`routing_log.json` (written by this run):

```json
[
  {
    "request_id": "req-001",
    "team": "team-checkout",
    "model": "support-bot",
    "status": "ROUTED",
    "served_version": "v3",
    "reason": "routed to support-bot v3 (eval_score=0.93); quota OK: 8000 tokens remaining before this request"
  },
  {
    "request_id": "req-002",
    "team": "team-search",
    "model": "support-bot",
    "status": "REJECTED",
    "served_version": null,
    "reason": "quota exceeded: request needs 800 tokens, team 'team-search' has 300 remaining (4700/5000 used)"
  },
  {
    "request_id": "req-003",
    "team": "team-docs",
    "model": "doc-summarizer",
    "status": "REJECTED",
    "served_version": null,
    "reason": "no promoted version registered for model 'doc-summarizer' -- the registry has no production-ready version to serve this request against"
  },
  {
    "request_id": "req-004",
    "team": "team-checkout",
    "model": "support-bot",
    "status": "ROUTED",
    "served_version": "v3",
    "reason": "routed to support-bot v3 (eval_score=0.93); quota OK: 6500 tokens remaining before this request"
  },
  {
    "request_id": "req-005",
    "team": "team-mobile",
    "model": "support-bot",
    "status": "REJECTED",
    "served_version": null,
    "reason": "no quota configured for team 'team-mobile' -- refusing to route without a known quota"
  }
]
```

`team_quotas.next.json` (written by this run):

```json
{
  "team-checkout": {
    "token_quota": 20000,
    "tokens_used": 15500
  },
  "team-search": {
    "token_quota": 5000,
    "tokens_used": 4700
  },
  "team-docs": {
    "token_quota": 8000,
    "tokens_used": 1000
  }
}
```

## Design notes (why it's built this way)

- **The registry is checked before quota, and short-circuits everything below it.** A request
  against a model with no promoted version is rejected outright — Session 9.4's core registry
  argument, made concrete: a model existing in the registry (even `staged`, even with a great
  `eval_score`) is not the same claim as it being safe to serve. Checking quota first would waste
  effort validating a team's headroom for a request that can never be routed anyway, and would
  produce a misleading "quota exceeded" reason on a request that was never routable to begin with.
- **Quota enforcement fails closed for unknown teams.** `team_quotas` not having an entry for a
  team is treated as "not allowed," not "unlimited" — an unconfigured quota is a policy gap, not a
  free pass, mirroring 9.5's argument that quota exhaustion has to be a deliberate, visible policy
  decision, not a silent failure in either direction.
- **`team_quotas` is mutated in place across the whole batch, not reset per request.** This is what
  makes the simulation actually enforce quota rather than just checking it once and forgetting —
  `req-004`'s quota check sees `req-001`'s consumption already applied, exactly like a real
  gateway's running ledger would.
- **The router's real output is the routing log and the updated quota file, not a printed
  verdict.** Mirroring Session 8.6's GitOps controller, this script writes both artifacts to disk
  specifically so a real platform's next reconciliation or billing cycle would have something to
  read, not just a transcript a human happened to be watching.

## Checking your work

If you're comparing this against your own filled-in `codebase/exercises/week-09/session-9.6/`
attempt: run the script against the provided files and confirm your output matches this file's,
decision-for-decision and reason-for-reason.
