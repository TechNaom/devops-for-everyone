# Scaling Worksheet: RAG & Agent Infrastructure Across Five Surfaces

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `rag-scaling-solution.md` once you've made a genuine attempt.

## Part 1 — Reindexing cadence and ownership

1. **Should every collection across all five surfaces get the same
   24-hour freshness SLA `lumen-support`'s `billing` collection had? What
   would you set for each surface instead, and why?** ___FILL_ME___
   (Think about `daily_query_volume`, `criticality`, and how fast each
   surface's underlying source content actually changes.)
2. **Who owns a given collection's reindex job and its freshness
   monitoring — the team that built the surface consuming it, or a
   central platform team?** ___FILL_ME___ (Consider: `product` is shared
   across `support-chatbot`, `sales-assistant`, and `onboarding-agent` —
   three different surfaces, one collection. Who's responsible if it goes
   stale?)
3. **What would you do differently, operationally, for a collection used
   by multiple surfaces (like `product`) versus one used by only a single
   surface (like `hr-policies`)?** ___FILL_ME___

## Part 2 — Confidence threshold and escalation policy by criticality

1. **Should `support-chatbot` and `internal-kb-search` use the same
   confidence threshold and the same escalate-vs-answer-anyway policy?**
   ___FILL_ME___ (Tie this to each surface's stated `criticality` in
   `rag-surfaces-baseline.json`.)
2. **What should happen when `legal-research-assistant` retrieves
   low-confidence context — the same "escalate to a human" behavior as a
   customer-facing surface, or something different, given its internal,
   expert audience?** ___FILL_ME___
3. **Design a concrete confidence-threshold table across all five
   surfaces — not just "high/medium/low," actual numbers you'd set and
   the reasoning for why each one differs (or doesn't) from the
   others.** ___FILL_ME___

## Part 3 — Agent tool-call and cost-ceiling policy

1. **`sales-assistant` and `onboarding-agent` both have tool-calling
   access. Do they need the same tool-call depth limit and cost ceiling,
   or should these differ given their different tools and different
   failure consequences (a bad CRM update vs. an incorrectly provisioned
   account)?** ___FILL_ME___
2. **What egress allowlist would you specify for each of the two
   tool-calling surfaces — which specific external endpoints should each
   one's tools be allowed to reach, and why not more?** ___FILL_ME___
   (Reference Session 11.4's and this session's Sub-topic 4 argument for
   why this needs to be an explicit allowlist, not an open default.)
3. **How would you actually determine the right tool-call depth limit for
   each of these two surfaces, rather than picking a number that feels
   safe?** ___FILL_ME___ (This session's Sub-topic 4 go-deeper box argues
   against picking a number with no reference to real usage data — what
   would "real usage data" mean concretely for a newly-launched surface
   that doesn't have months of production history yet?)
4. **`support-chatbot`, `internal-kb-search`, and `legal-research-assistant`
   have no tool-calling access at all. Does that mean they need zero
   infra-layer bounding, or is there still something worth bounding even
   for a read-only RAG surface?** ___FILL_ME___
