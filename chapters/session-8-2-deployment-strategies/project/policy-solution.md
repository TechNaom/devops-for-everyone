# Strategy Solution: Choosing a Deployment Strategy Across a Real Service Fleet

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific choices for the borderline cases;
what should match is the *shape* of the reasoning: the right strategy
depends on the service's actual properties (statefulness, cross-request
dependency, compute cost, how bad a brief bad release is), not a blanket
rule like "GPU means canary" or "correctness-critical means blue-green."

## Part 1 — Per-service assignments

| Service | Strategy | Why |
|---|---|---|
| 1. `internal-metrics-api` | **Rolling** | Stateless, cheap general-purpose compute, low stakes if briefly wrong, requests are fully independent of each other. This is exactly the profile rolling is built for — no doubled infrastructure cost buys any real safety benefit here, because there's nothing dangerous about the mixed-version window to begin with. |
| 2. `checkout-payments-svc` | **Blue-green** | Correctness-critical and the team specifically wants rollback in seconds, not minutes — that's blue-green's defining strength. 8 replicas of ordinary payment-processing compute doubling briefly is an easily absorbed cost, unlike GPU capacity would be, so there's no strong cost objection to picking the safest option here. |
| 3. `chat-assistant-svc` | **Canary** | GPU-backed (rules out blue-green's 2x GPU cost as the default) and has cross-request state within a conversation (rules out rolling's mixed-version window, per this session's own worked scenario — this is literally the service that story happened to). Canary bounds blast radius without doubling the GPU fleet, and gives the team a chance to catch a quality regression on a small slice of traffic before it reaches every conversation. |
| 4. `fraud-scoring-svc` | **Canary** | Also GPU-backed, so blue-green's 2x GPU cost is still a real objection. Requests here genuinely are independent, so rolling's specific *mixed-conversation* danger doesn't apply — but a bad fraud model can still cause real harm (blocking legitimate transactions, approving fraud) on every request that reaches it, and rolling has no "watch and decide" step to catch that before it's live everywhere. Canary's small-slice-then-watch approach protects against a bad model's *decision quality*, not just against the mixed-conversation problem, which is exactly why it's still the right choice here even without the conversational-state issue. |
| 5. `session-cache-svc` | **Blue-green** | Not GPU-backed, not a model — but a real risk neither rolling nor canary handles well: two versions with incompatible serialization formats reading and writing the *same shared cache* at once. Both rolling and canary guarantee a period where old and new versions coexist and share that cache; blue-green's instant, all-at-once cutover is the only one of the three that avoids any window where both formats are live against the same data simultaneously. |
| 6. `nightly-batch-recommender` | **Rolling** (though the choice barely matters) | No live traffic means there's no user-facing blast radius to bound and no urgency around rollback speed — a bad batch run simply doesn't produce fresh recommendation data until it's fixed and re-run, which is a data-freshness problem, not an outage. Rolling is the simplest, cheapest option, and there's no real safety benefit to paying for blue-green's doubled infrastructure or canary's staged rollout complexity when nothing is watching live traffic anyway. |

## Part 2 — The hard pair: `chat-assistant-svc` vs. `fraud-scoring-svc`

1. **What makes `chat-assistant-svc`'s requests not independent:** a
   model conversation's later turns are answered *in the context of*
   earlier turns — the model's prior response is part of what it
   considers when generating the next one. If a rolling deployment routes
   turn 1 to an old-model instance and turn 2 (in the same conversation)
   to a new-model instance, the two turns can visibly contradict each
   other, because the two model versions don't share a consistent
   "memory" of what was just said. That's specifically a rolling-strategy
   risk — it doesn't apply to blue-green (no mixed versions ever coexist)
   or, in practice, much to canary either, since a well-implemented canary
   would ideally keep a given session pinned to one version throughout its
   canary exposure.
2. **Does independence make rolling safe for `fraud-scoring-svc`? No.**
   The mixed-conversation problem specifically doesn't apply, because
   there's no cross-request state to corrupt — but rolling still has no
   built-in mechanism to catch a *quality* regression before it's live on
   the whole fleet. If the new fraud-scoring model has a subtly worse
   false-positive or false-negative rate, rolling will happily roll it out
   to 100% of the fleet on schedule regardless, because rolling's
   progression is driven by time/batches, not by whether the new version
   is actually behaving well. That's a different risk than the
   conversation-consistency problem, but it's still a real one, and it's
   exactly what canary's "watch metrics, then decide" step exists to
   catch.
3. **Same strategy, not a coincidence.** It reveals that "are requests
   independent of each other" is only one of the reasons to prefer canary
   over rolling — the other is "can a bad version's *decision quality* do
   real harm before anyone notices," which applies to `fraud-scoring-svc`
   even without any cross-request state. Canary earns its place for two
   separable reasons, and a service can need it for either one, or both at
   once (as `chat-assistant-svc` does).

## Part 3 — `session-cache-svc`: rolling and canary both handle this badly

1. **Why rolling risks corruption:** during a rolling update, some
   instances run the old serialization format and some run the new one,
   and if they're all reading and writing the *same shared cache*
   simultaneously, an old-format instance can write an entry a new-format
   instance can't correctly parse (or vice versa) — this has nothing to
   do with being a model; it's a data-compatibility problem any stateful
   shared-storage service can have the moment two incompatible versions
   touch the same data at once.
2. **Canary doesn't fix this either.** Canary limits *how much traffic*
   reaches the new version, but it doesn't eliminate the window where old
   and new versions are both live and both touching the same shared
   cache — it just shrinks the blast radius of *how many requests* hit the
   corruption risk, not the risk itself. A small percentage of corrupted
   cache entries is still corruption, and because the cache is shared, an
   old-format instance could still be handed a new-format entry it can't
   read, regardless of how small the canary slice is.
3. **What blue-green actually gives you here:** an instant, all-at-once
   cutover means there is never a moment where old-format and new-format
   instances are both live against the shared cache at the same time —
   either 100% of live traffic is on the old format or 100% is on the
   new one. That's the one property rolling and canary structurally can't
   offer for a shared-mutable-state service like this, regardless of how
   the traffic percentage or batch size is tuned.

## Part 4 — `nightly-batch-recommender`

The strategy choice is real but low-stakes here specifically *because*
"blast radius" and "rollback speed" both depend on live traffic being
protected, and this service has none. Blast radius normally means "how
much user-facing traffic can a bad version reach before it's caught" —
with no live traffic at deploy time, there's no user-facing surface for a
bad version to reach until the next scheduled run, so the strategy's job
of limiting exposure during the *deploy itself* doesn't have anything to
protect. Rollback speed normally matters because a bad live release is
actively causing harm every second it stays live — here, a bad release
just means the next scheduled run produces bad output, which gets caught
(hopefully) before anything downstream consumes it, and fixed on the
team's own schedule rather than under outage pressure. This doesn't mean
the choice is meaningless — a genuinely broken deploy could still crash
the batch job entirely, which is worth catching — but it does mean the
elaborate safety machinery of blue-green or canary is solving a problem
this specific service doesn't really have, which is itself the useful
lesson: not every service needs the most cautious available strategy.
