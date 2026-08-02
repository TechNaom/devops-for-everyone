# Strategy Worksheet: Choosing a Deployment Strategy Across a Real Service Fleet

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Assign a strategy to each of the 6 services

For each service from `scenario.md`, choose **rolling**, **blue-green**,
or **canary**, and justify it in two or three sentences using this
session's actual trade-offs — not a one-word reason.

| Service | Your strategy | Why |
|---|---|---|
| 1. `internal-metrics-api` | ___FILL_ME___ | ___FILL_ME___ |
| 2. `checkout-payments-svc` | ___FILL_ME___ | ___FILL_ME___ |
| 3. `chat-assistant-svc` | ___FILL_ME___ | ___FILL_ME___ |
| 4. `fraud-scoring-svc` | ___FILL_ME___ | ___FILL_ME___ |
| 5. `session-cache-svc` | ___FILL_ME___ | ___FILL_ME___ |
| 6. `nightly-batch-recommender` | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — The hard pair: `chat-assistant-svc` vs. `fraud-scoring-svc`

Both are GPU-backed, both make high-stakes decisions, and a naive rule
("GPU-backed means canary") would assign the same strategy to both without
asking why.

1. What specifically makes `chat-assistant-svc`'s requests *not*
   independent of each other, and why does that matter for choosing a
   deployment strategy? ___FILL_ME___
2. `fraud-scoring-svc`'s requests genuinely are independent of each other
   — no request depends on a previous one. Does that mean rolling is safe
   for it, since the mixed-version-conversation problem doesn't apply?
   Why or why not — what other risk does `fraud-scoring-svc` still carry
   that argues against rolling anyway? ___FILL_ME___
3. If both services end up with the same strategy assignment, is that a
   coincidence, or does it reveal that "requests are independent" isn't
   the only thing that matters? Explain. ___FILL_ME___

## Part 3 — `session-cache-svc`: a case rolling and canary both handle badly

`session-cache-svc` isn't GPU-backed and isn't a model at all, but it has
a property that makes both rolling *and* canary risky in a way neither
strategy is built to handle: two versions with different serialization
formats reading and writing the same shared cache simultaneously.

1. Why does a rolling deployment risk corrupting cache entries here, even
   though `session-cache-svc` isn't a model-serving service? ___FILL_ME___
2. Would canary make this safer, given it limits how much traffic reaches
   the new version at once? Why or why not? ___FILL_ME___
3. What does blue-green's all-at-once cutover give `session-cache-svc`
   specifically that neither rolling nor canary can, given the shared
   serialization-format risk? ___FILL_ME___

## Part 4 — `nightly-batch-recommender`: does the strategy even matter here?

1. Given that this service serves no live traffic, is choosing a
   deployment strategy for it actually a meaningful decision, or is this
   a trick entry in the table? Justify your answer using what "blast
   radius" and "rollback speed" actually mean when there's no live
   traffic to protect. ___FILL_ME___
