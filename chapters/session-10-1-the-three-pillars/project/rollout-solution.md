# Rollout Solution: Observability Priority for cartwheel-retail

This is a reference — full reasoning, not just a table. Real teams could
land on a slightly different specific top-3 list; what should match is
the *shape* of the reasoning: prioritize by where the call graph is most
central and where incidents already concentrate, sequence pillars by
which gap the incident timeline actually shows costing the most time, and
treat "no dashboard at all" as a distinct problem from "no tracing."

## Part 1 — Fan-in counts and the top 3

Computed directly from `service-call-graph.json`'s `"calls"` arrays:

| Service | Fan-in | Incidents (90d) | Priority rank | Why |
|---|---|---|---|---|
| api-gateway | 0 | 1 | 7 | Entry point, not a hidden dependency — its own dashboard already tells the on-call engineer what they need to know first (is the alert real). Low incident count, nothing to gain from deeper instrumentation here specifically. |
| auth-service | 1 | 0 | 9 | Leaf service, zero incidents, lowest fan-in of any service with a caller. Nothing in the data suggests this is ever the problem. |
| catalog-service | 1 | 2 | 4 | Mid-chain, calls two downstream services, moderate incident count. A reasonable next-quarter candidate but doesn't out-rank the top 3 below. |
| pricing-service | 1 | 1 | 8 | Leaf service downstream of catalog-service, low incident count. |
| **inventory-service** | **2** | **4** | **1** | Highest fan-in of any service in the graph (both `catalog-service` and `checkout-service` depend on it) *and* the highest incident count. It's exactly the node this chapter's Sub-topic 3 describes: a shared dependency where trouble concentrates precisely because multiple call paths converge on it. It was also where the investigation's trail went cold twice in the actual incident (14:35–15:05, then again 15:35–16:50) before the engineer found the real cause one hop further downstream. |
| checkout-service | 1 | 3 | 3 | Not the highest fan-in, but it's the request's entry point for this whole incident category (every checkout request starts here) and has fan-out to 3 services — meaning it's exactly the node where "which downstream call is actually slow" has to be guessed without tracing. Third-highest incident count. |
| payment-service | 1 | 1 | 6 | Leaf service, was checked first in the incident purely by guess and turned out to be a dead end — a data point *against* it being high-priority, not for it. |
| notification-service | 1 | 0 | 9 (tie) | Leaf service, zero incidents, second dead end checked in the incident. |
| **legacy-stock-db-proxy** | 1 | 2 | **2** | Lowest fan-in of the top 3, but this is the actual root cause of the incident, and — critically — it had **no metrics dashboard at all**, a strictly worse gap than "we have metrics but no trace." A service nobody is even watching is a higher risk than a well-monitored one with no tracing, which is why this ranks above `catalog-service` despite a similar incident count and lower fan-in. |

**Top 3 for deep instrumentation this quarter: `inventory-service`,
`legacy-stock-db-proxy`, `checkout-service`.** The common thread isn't
"busiest service" or "most code" — it's *structural centrality plus
demonstrated incident history*: two are converge-points multiple call
paths depend on, and the third is the entry point where blind guessing
about which downstream call to check actually happened, on the record,
for over an hour.

## Part 2 — Tracing first, not structured logging

1. **Choice: tracing, company-wide, this quarter.**
2. **Why, using the metrics → traces → logs flow:** `cartwheel-retail`
   already has the first pillar (metrics) — the alert firing at 14:02
   worked exactly as intended. The gap that actually cost the most time
   in the incident is the *second* step of the flow: knowing which
   service in the chain to look at next. That's precisely what tracing
   answers and what logs, even structured ones, do not — a structured
   log format makes searching *within* a service faster, but it still
   requires already knowing *which* service to search. Adding structured
   logging first would speed up the investigation once the engineer
   finally landed on `inventory-service`, but it does nothing about the
   90 minutes spent guessing which service to check *before* that.
3. **Directly addresses 14:05–15:35:** with trace context propagated
   through every hop, the single trace for one of the slow checkout
   requests would show self-time concentrated in `inventory-service`'s
   call to `legacy-stock-db-proxy` immediately — the same kind of
   span breakdown this session's Core exercise computes. The engineer
   would never have needed to check `payment-service`,
   `notification-service`, `catalog-service`, or `pricing-service` at
   all; the trace rules them out in seconds by simply not showing
   significant self-time in any of them.
4. **What tracing alone still wouldn't fix:** a trace would show that
   time is being spent in `inventory-service`'s call to
   `legacy-stock-db-proxy`, but pinpointing that the specific cause was
   *connection-pool exhaustion on 1 in 4 calls* still benefits from a
   good log line at `legacy-stock-db-proxy` itself — exactly the "trace
   narrows to a service, logs explain the specific cause" pattern from
   Sub-topic 4. Tracing turns this into a 2-minute "it's
   `legacy-stock-db-proxy`" instead of a 90-minute guessing game, but a
   final few minutes of log-reading at that one specific service is
   still the right last step, not eliminated entirely — just made
   fast and targeted instead of company-wide and blind.

## Part 3 — General rules

1. **Prioritize by fan-in (structural centrality) combined with recent
   incident history, not either alone.** Fan-in alone would over-rank a
   busy-but-reliable shared service; incident count alone would chase
   noise on a service that happened to have one unrelated bad quarter.
   The combination — a service many others depend on *and* one that
   keeps showing up in real incidents — is a much stronger signal that
   deep instrumentation there will pay off the next time something
   breaks. `legacy-stock-db-proxy`'s inclusion despite low fan-in is the
   deliberate exception: a demonstrated root cause with zero existing
   visibility overrides a purely structural ranking.
2. **When metrics already exist, add tracing before structured logging
   in a multi-service system** — the general principle is: fix the step
   in the debugging flow that's actually the bottleneck. In a
   single-service or monolithic system, this flips — there's no
   cross-service "which service" question to answer, so structured,
   searchable logging is usually the higher-value next investment once
   metrics exist, because the entire investigation happens inside one
   service's own logs anyway. The condition that flips the answer is
   architectural: tracing's marginal value comes specifically from
   having multiple services in a call chain: no fan-out, no benefit.
3. **The blind spot — an unmonitored dependency — needs a process, not a
   pillar: a service inventory / dependency registry that's checked
   against the metrics rollout, not assumed to be complete.** Neither
   tracing nor structured logging automatically discovers a service that
   was never registered for monitoring in the first place; tracing would
   have surfaced `legacy-stock-db-proxy`'s *name* the moment a span for
   it appeared in a trace (which is a real, valuable side benefit — a
   trace makes every hop visible even for a hop nobody thought to add a
   dashboard for), but the systemic fix is a periodic audit — e.g., "does
   every service listed in the deployment manifest / service registry
   also have a metrics dashboard" — run on a schedule, not discovered by
   accident during the next multi-hour outage.
