# Rollout Worksheet: Observability Priority for cartwheel-retail

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `rollout-solution.md` once you've made a genuine attempt.

## Part 1 — Which three services get deep instrumentation first?

Using `service-call-graph.json` (fan-out, incident counts) and
`incident-timeline.md` (where the 3 hours were actually lost), rank the
9 services and pick the **top 3** to instrument deeply this quarter.

| Service | Fan-in (# services that call it) | Incidents (90d) | Your priority rank | Why |
|---|---|---|---|---|
| api-gateway | ___FILL_ME___ | 1 | ___FILL_ME___ | ___FILL_ME___ |
| auth-service | ___FILL_ME___ | 0 | ___FILL_ME___ | ___FILL_ME___ |
| catalog-service | ___FILL_ME___ | 2 | ___FILL_ME___ | ___FILL_ME___ |
| pricing-service | ___FILL_ME___ | 1 | ___FILL_ME___ | ___FILL_ME___ |
| inventory-service | ___FILL_ME___ | 4 | ___FILL_ME___ | ___FILL_ME___ |
| checkout-service | ___FILL_ME___ | 3 | ___FILL_ME___ | ___FILL_ME___ |
| payment-service | ___FILL_ME___ | 1 | ___FILL_ME___ | ___FILL_ME___ |
| notification-service | ___FILL_ME___ | 0 | ___FILL_ME___ | ___FILL_ME___ |
| legacy-stock-db-proxy | ___FILL_ME___ | 2 | ___FILL_ME___ | ___FILL_ME___ |

(Fill in fan-in yourself by counting how many other services list each
one in their `"calls"` array in `service-call-graph.json`.)

## Part 2 — Which pillar gets rolled out company-wide first: tracing or structured logging?

`cartwheel-retail` already has metrics everywhere. Budget covers **one**
of tracing or structured logging, company-wide, this quarter — not both.

1. **Your choice:** ___FILL_ME___ (tracing or structured logging)
2. **Justify using this chapter's Sub-topic 4 debugging flow** (metrics →
   traces → logs, each pillar narrowing the previous one): ___FILL_ME___
3. **Specifically address the incident timeline** — which of the two
   pillars would have prevented the engineer from spending 14:05–15:35
   (an hour and a half) checking `payment-service`, `notification-service`,
   `catalog-service`, and `pricing-service` one at a time, and why:
   ___FILL_ME___
4. **Specifically address the part your chosen pillar does NOT fix** —
   is there a piece of this incident your choice, rolled out alone,
   still wouldn't have solved quickly? ___FILL_ME___

## Part 3 — General rules, not just this incident

1. **A rule for deciding which services get deep instrumentation first,
   that would generalize past this specific incident** — should it be
   based on fan-in (how central a service is in the call graph),
   historical incident count, or something else? Justify:
   ___FILL_ME___
2. **A rule for sequencing pillars** — when metrics already exist and a
   team has to add exactly one of tracing or structured logging before
   the other, what's the general principle for which one comes first,
   and is there a condition under which the answer should flip?
   ___FILL_ME___
3. **The blind spot this incident exposes that neither pillar directly
   fixes** — `legacy-stock-db-proxy` had no metrics dashboard at all,
   which is a separate problem from "we have metrics but not tracing."
   What process (not a pillar) would catch a dependency like this before
   it becomes the hidden root cause of a 3-hour investigation?
   ___FILL_ME___
