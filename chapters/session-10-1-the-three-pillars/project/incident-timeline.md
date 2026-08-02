# Incident Timeline: The Three-Hour Checkout Slowdown

**Company:** cartwheel-retail
**Date:** a Tuesday, mid-afternoon, normal traffic
**Symptom:** checkout p99 latency alert fires — checkout requests that normally complete in ~400ms are taking 4-6 seconds

## What the on-call engineer had available

Metrics only — dashboards and alerting for all 9 services, each showing
that service's own request count, error rate, and latency percentiles.
No structured logging (logs are free-text, un-indexed, one file per
service, searchable only with `grep` after SSHing into a box). No
tracing at all — no trace IDs, no span propagation, nothing connecting
one service's handling of a request to any other service's handling of
the *same* request.

## The actual timeline

- **14:02** — Alert fires: checkout p99 latency > 3000ms (threshold 1000ms). Severity: high. On-call engineer acknowledges.
- **14:03** — `checkout-service`'s own dashboard confirms the alert: p99 is genuinely elevated. But `checkout-service`'s own CPU, memory, and error rate all look normal — nothing on its own dashboard says *why* it's slow, only that it is.
- **14:05 – 14:20** — Engineer starts checking `checkout-service`'s three downstream calls one at a time, starting with the one they *guess* is most likely: `payment-service`. Fifteen minutes spent confirming `payment-service`'s own latency dashboard is completely normal — a dead end.
- **14:20 – 14:35** — Same process against `notification-service`. Also normal. Another dead end.
- **14:35 – 15:05** — Same process against `inventory-service` — this one's dashboard *does* show slightly elevated latency, but not dramatically so, and it's not obviously the smoking gun (its own p99 is up maybe 200ms, nowhere near enough to explain a 4-6 second checkout delay on its own). The engineer isn't confident this is the actual cause and keeps looking elsewhere first.
- **15:05 – 15:35** — Engineer backs up a level and checks `catalog-service` and `pricing-service` (both upstream of `inventory-service`, called earlier in the request) on the theory that maybe the delay is happening earlier in the chain. Both look normal.
- **15:35 – 16:50** — Engineer returns to `inventory-service`, this time SSHing in and grepping its free-text logs by hand for the approximate time window, cross-referencing timestamps against the checkout alert manually (no trace ID exists to search by — just eyeballing timestamps and guessing which log lines might belong to which request). Eventually finds a pattern: `inventory-service` is making a call to `legacy-stock-db-proxy` — a dependency the engineer didn't even have a dashboard for, because it predates the current metrics rollout and was never added.
- **16:50 – 17:05** — Engineer manually times a request to `legacy-stock-db-proxy` directly and confirms it: a connection-pool exhaustion issue is making roughly 1 in 4 calls to `legacy-stock-db-proxy` take 3-4 seconds instead of the normal ~50ms. `inventory-service` was blocking on that call the whole time, and `checkout-service` was blocking on `inventory-service`.
- **17:05** — Root cause identified and mitigated (connection pool size increased as an immediate fix). **Total time: just over 3 hours**, most of it spent manually checking services one at a time in roughly the wrong order, and the actual culprit (`legacy-stock-db-proxy`) wasn't even visible on any dashboard the engineer already had.

## What made this slow, specifically

- **No trace meant no way to see the request's actual path.** The engineer had to guess which of `checkout-service`'s three downstream calls to check first, and guessed wrong twice before getting to `inventory-service`.
- **`inventory-service`'s own elevated latency (+200ms) understated the real problem**, because most of the damage was happening one hop further downstream, in `legacy-stock-db-proxy` — a dependency that had no metrics dashboard at all.
- **No structured logs and no trace ID meant correlating "this specific slow checkout request" with "this specific inventory-service log line" required manually eyeballing timestamps** — slow, error-prone, and only possible at all because the engineer happened to narrow the time window enough first.
- **The actual root-cause service (`legacy-stock-db-proxy`) wasn't in the metrics rollout in the first place** — a gap the investigation surfaced by accident, not by design.
