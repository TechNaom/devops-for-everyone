# Scenario: Cache-Threshold and Quota-Exhaustion Policy for a Real Gateway

The Core exercise's `gateway_sim.py` makes two decisions with hardcoded,
unexplained behavior: it rejects a request outright the instant a team's
quota would be exceeded (no other option considered), and it doesn't
implement semantic caching at all — only exact-match. Both of those are
fine for a teaching exercise about the *mechanics* of routing, caching, and
quotas. Neither is a real policy a platform team could actually ship. This
project hands you two pieces of real data and asks you to design the policy
the exercise's simulator skipped.

## Part A: The quota-exhaustion decision

`gateway_state.json` is a snapshot of the `growth` team partway through its
1-hour window — the same team and the same numbers from the Core exercise.
`growth` has already used 2,800 of its 5,000-token budget on two requests,
and the next request in its queue (`r7`, tagged `"capability"`, estimated at
2,600 tokens) would push it to 5,400 — 400 tokens over budget.

The Core exercise's simulator has exactly one move here: `REJECTED`, full
stop. A real gateway has at least three:

- **Hard reject** — refuse the request outright, the same as the exercise. The caller gets an explicit failure and has to decide what to do next (retry later, drop the feature, escalate for a quota increase).
- **Degrade to a cheaper model** — instead of rejecting, silently (or with a flag) reroute the request to a cheaper, lower-capability model that costs fewer tokens, so it fits inside the remaining budget.
- **Queue** — hold the request until the next time window resets (or until the team's usage drops, if usage is tracked on a rolling basis), and serve it then instead of failing or degrading it now.

None of these is unconditionally correct. Which one is right plausibly
depends on the request's priority tag (`"cost"` vs. `"capability"`), how
close to the edge of the budget the request is, and what the actual
downstream cost of each option is — a degraded answer might be actively
wrong for a task that specifically needed frontier-model reasoning; a
queued request might arrive too late to be useful at all.

## Part B: The semantic-cache near-miss

`semantic_cache_log.json` contains eight real (new prompt, previously-cached
prompt) pairs from `answer-svc`'s traffic, each with a similarity score a
semantic-cache layer computed, and a ground-truth column — established after
the fact by a human reviewer comparing the two prompts' actual required
answers — showing whether serving the cached response would genuinely have
been correct.

Look at the pattern in the data before you design anything: similarity
scores do **not** cleanly separate the safe matches from the wrong ones.
`c4` (similarity 0.89) is a genuinely safe match. `c6` (similarity 0.90,
*higher* than c4) is not — it swaps "uptime commitment" for "response-time
commitment," a different question entirely. `c2`, `c5`, and `c8` (0.91,
0.93, 0.94) are all unsafe matches sitting *above* c4's safe 0.89. There is
no single threshold value that admits every safe match in this log and
excludes every unsafe one — the highest safe threshold that excludes all
unsafe matches (above 0.94) would also exclude c4 and c3, throwing away real
cache value; a threshold low enough to admit c4 (0.89 or below) admits every
unsafe match in the log too.

## What makes this harder than the Core exercise

<div class="output-block-context">
Core exercise:  implement routing, exact-match caching, and a single-mode
                quota check (allow or reject) against fixed data.
This project:   given real quota-exhaustion and cache-near-miss data,
                design what the gateway should actually DO under both
                kinds of pressure -- a quota decision that isn't just
                allow/reject, and a caching policy that has to admit
                similarity scores alone cannot be trusted to separate
                safe matches from wrong ones.
</div>

## Core path vs. Pro path in this session

The Core-path takeaway: a gateway routes, caches exact repeats, and
enforces quotas — three mechanical decisions, cleanly separable, each with
one clear correct answer per request. The Pro-path judgment: quota
exhaustion has at least three legitimate responses with real trade-offs
between them, and a semantic-cache similarity threshold cannot be picked by
staring at one number in isolation — the data in this scenario is
specifically built to make a single "pick a good threshold" answer
insufficient on its own, the same way this session's lesson argues.
