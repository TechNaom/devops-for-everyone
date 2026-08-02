# Scenario: Choosing a Deployment Strategy Across a Real Service Fleet

A platform team runs six services through the same CD pipeline (the one
Session 8.1 built the release-readiness gate for). Every service currently
uses whatever deployment strategy its original author picked, mostly
copy-pasted from whichever Kubernetes example they found first — which
means several of them are using the wrong strategy for what they actually
are, and nobody has ever gone back to check.

Your job in this project isn't to write code — it's to **assign the right
deployment strategy to each service and justify it** using this session's
actual trade-offs (blast radius, infrastructure cost, rollback speed,
and — critically — whether requests to the service are independent of
each other or carry cross-request state).

## The six services

| # | Service | What it does | Replica count | Notes |
|---|---|---|---|---|
| 1 | `internal-metrics-api` | Serves internal dashboards their own dashboards' queries; stateless, low stakes if briefly wrong | 20 | Cheap general-purpose compute; a bad version is annoying, not dangerous |
| 2 | `checkout-payments-svc` | Handles in-flight checkout transactions; correctness-critical | 8 | A bad version could double-charge or drop a payment; the team wants to be able to undo a bad release in seconds, not minutes |
| 3 | `chat-assistant-svc` | GPU-backed conversational model serving; multi-turn conversations, each turn depends on prior turns | 10 (GPU) | This is `answer-svc` from Session 8.1's project, now live — this session's "worked scenario" story happened here |
| 4 | `fraud-scoring-svc` | GPU-backed model that scores a single transaction as fraud-risk or not; every request is independent — no conversation, no shared state between requests | 6 (GPU) | High-stakes decisions (a bad model could block legitimate transactions or approve fraud), but no two requests are related to each other the way `chat-assistant-svc`'s conversation turns are |
| 5 | `session-cache-svc` | In-memory store holding active user session state; a new version sometimes changes the internal serialization format for cached entries | 5 | Two versions with different serialization formats reading/writing the same shared cache can corrupt entries neither version can read correctly |
| 6 | `nightly-batch-recommender` | Offline batch job that recomputes recommendation data once per night; serves no live user traffic at all — its output is read by other services only after the job finishes | 3 (batch workers, no live traffic) | Deploying a new version has zero user-facing impact until the next scheduled run, whenever that happens |

## Why this is harder than just naming three strategies

The lesson taught rolling, blue-green, and canary as three options with
clear trade-offs. What it didn't do is tell you which one fits a specific
service — that judgment call depends on properties of the service itself:
is it stateless or stateful, are its requests independent of each other or
not, how expensive is its compute, how bad is a brief bad release, and how
fast does rollback actually need to be. Six services, six different
profiles — and at least one pair here (`chat-assistant-svc` and
`fraud-scoring-svc`) is deliberately similar on the surface (both
GPU-backed, both high-stakes) and different underneath (one has
cross-request state that matters, one doesn't), specifically so that
"GPU-backed, so canary" isn't a rule you can apply without actually
reasoning about *why*.

## Core path vs. Pro path in this session

The Core-path takeaway: rolling, blue-green, and canary trade off blast
radius, cost, and rollback speed differently, and you can simulate exactly
what each one looks like for a given fleet size. The Pro-path judgment:
picking the right strategy for a *specific* service means reasoning about
that service's actual properties — not defaulting to whatever's cheapest,
or whatever "feels safest," or a rule as blunt as "GPU means canary, always."
