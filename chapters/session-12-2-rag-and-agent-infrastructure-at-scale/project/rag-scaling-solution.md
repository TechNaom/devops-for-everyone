# Scaling Solution: RAG & Agent Infrastructure Across Five Surfaces

This is a reference — full reasoning, not just a checklist. Real teams
could land on slightly different specific numbers; what should match is
the *shape* of the reasoning: policy is differentiated by actual
criticality and risk, not applied as one blanket rule or five
uncoordinated independent ones, and every number traces back to a
concrete property in `rag-surfaces-baseline.json` rather than a gut feel.

## Part 1 — Reindexing cadence and ownership

1. **Freshness SLA per surface, not one blanket 24 hours:**
   `support-chatbot` keeps the 24-hour SLA — high query volume (4,200/day),
   high criticality, and it directly quotes dollar amounts, so the cost of
   staleness is exactly what the lesson's incident already demonstrated.
   `sales-assistant`'s `pricing` collection also gets a tight SLA, ideally
   tighter — 12 hours — since a stale price quoted live on a sales call is
   just as damaging as a stale refund policy, and pricing can change on
   short notice (promotions, discounts). `onboarding-agent`'s collections
   (shared `product`, `billing`) inherit whatever SLA those collections
   already have from `support-chatbot` — see question 2, this is a shared-
   collection question, not a per-surface one. `internal-kb-search` can run
   a much looser SLA, e.g. weekly, since engineering docs and HR policy
   change slowly and the audience is internal with lower single-answer
   stakes. `legal-research-assistant` sits in between — legal/compliance
   documents don't change daily, but the downstream risk of stale contract
   language is real, so a 72-hour SLA with a clear "last reindexed" surfaced
   directly in the tool's UI (so a researcher can see staleness themselves)
   is a reasonable middle ground rather than either extreme.
2. **Ownership for shared collections:** A central platform team should own
   the reindex job and freshness monitoring for any collection consumed by
   more than one surface — `product` (used by three surfaces) is exactly
   this case. The reasoning: if `support-chatbot`'s team owned `product`'s
   reindex pipeline, `sales-assistant`'s and `onboarding-agent`'s teams
   would have zero visibility into, or control over, a freshness SLA they
   depend on just as much — which recreates `lumen-support`'s original
   problem at the ownership level instead of the monitoring level: a gap
   nobody who depends on the data can see or is accountable for.
   Single-surface collections (`hr-policies`, `pricing`) can stay owned by
   the team that built the surface consuming them, since there's no
   cross-team coordination cost to get wrong.
3. **Shared vs. single-surface collections, operationally:** A shared
   collection needs its freshness SLA, and any change to that SLA,
   explicitly communicated to every consuming surface's team — a platform
   team unilaterally loosening `product`'s SLA from 24 to 48 hours because
   it looks fine for `internal-kb-search`'s use case would silently degrade
   it for `support-chatbot` and `sales-assistant`, who never agreed to
   that. A single-surface collection's SLA is that team's own call, made
   without needing sign-off from anyone else.

## Part 2 — Confidence threshold and escalation policy by criticality

1. **`support-chatbot` vs. `internal-kb-search` — different policies:**
   No, they should not share a threshold or an escalation policy.
   `support-chatbot` is high-criticality, customer-facing, and quotes
   dollar amounts — its escalate/refuse threshold should be relatively
   high (e.g., 0.65) and its default on breach should be a hard refuse-
   and-hand-off-to-a-human, not a hedge-and-answer. `internal-kb-search`
   is low-criticality, internal-only, and its users are the same engineers
   who wrote the underlying docs — a lower threshold (e.g., 0.45) with a
   soft hedge ("I'm not fully confident, here's my best guess, verify
   against the source doc") is a reasonable default, since the audience
   can sanity-check the answer themselves and the cost of an occasional
   wrong internal-search answer is low.
2. **`legal-research-assistant`'s low-confidence behavior:** Different
   from a customer-facing surface, but not simply "looser." The right
   default is a hard hedge with mandatory source citation — always show
   the underlying retrieved passage alongside any low-confidence answer,
   framed explicitly as "low confidence, verify against source" rather
   than either a confident-sounding answer or a hard refusal. Legal
   researchers are domain experts capable of evaluating a cited source
   themselves; hard-refusing would be overly conservative for an expert
   audience doing exactly the kind of research this tool exists for, but
   silently answering with the model's usual confident tone (the failure
   mode from Sub-topic 2) is still the wrong default given the downstream
   risk if a low-confidence answer gets trusted without checking the
   citation.
3. **Concrete threshold table:**

   | Surface | Min confidence | Below-threshold behavior |
   |---|---|---|
   | `support-chatbot` | 0.65 | Hard refuse, hand off to human support |
   | `sales-assistant` | 0.60 | Hard refuse for pricing/CRM-affecting answers; soft hedge for general product Q&A |
   | `internal-kb-search` | 0.45 | Soft hedge, show retrieved source |
   | `onboarding-agent` | 0.60 | Hard refuse before any tool call that writes account state; soft hedge for informational answers |
   | `legal-research-assistant` | 0.55 | Soft hedge, mandatory source citation |

   The pattern: any surface where a low-confidence answer could directly
   cause a wrong dollar amount, a bad CRM write, or an incorrect account
   provisioning action gets a higher threshold and a hard-refuse default.
   Internal, read-only, expert-audience surfaces get a lower threshold and
   a softer hedge, because the audience itself is part of the safety net.

## Part 3 — Agent tool-call and cost-ceiling policy

1. **`sales-assistant` vs. `onboarding-agent` — different bounds:** They
   should not share identical limits, because their tools carry different
   failure consequences. `sales-assistant`'s CRM tools are largely
   corrective (a bad CRM update can be manually fixed by a rep or manager
   reviewing the record) — a moderate depth limit (e.g., 10 calls/turn)
   and a moderate per-session cost ceiling are reasonable.
   `onboarding-agent`'s account-provisioning API is harder to cleanly
   undo (a wrongly-provisioned account can affect a real customer's first
   experience with the product) — this argues for a *tighter* depth
   limit specifically around provisioning-API calls (e.g., no more than 2
   provisioning calls per session, regardless of the general tool-call
   depth limit), even though its general browsing/lookup-style tool calls
   can use a similar limit to `sales-assistant`'s. The lesson here: the
   bound isn't just "pick one number per surface" — it can be
   tool-specific within a surface, tighter for higher-consequence actions.
2. **Egress allowlists per surface:** `sales-assistant`'s tools should be
   allowlisted to exactly the CRM system's API endpoint(s) — nothing else,
   since there's no legitimate reason a sales-assistant tool call ever
   needs to reach an arbitrary external host. `onboarding-agent`'s tools
   should be allowlisted to the account-provisioning API and the internal
   ticketing API specifically, and nothing else. Neither surface should
   have general web-browsing tool access at all in this baseline (unlike
   the lesson's browsing-plus-ticketing agent example) — an explicit,
   named, narrow allowlist per surface, not a shared "anything internal"
   default, is what actually prevents an injected instruction from
   redirecting a tool call somewhere unintended (Session 11.4's argument,
   applied here).
3. **Setting the depth limit for a newly-launched surface with no
   production history:** Start conservative — a limit low enough that it
   would only be reached by unusually long legitimate sessions based on
   the *design* of the surface's typical task (e.g., account onboarding
   is normally a 3-6 step conversation, so an initial limit of 8-10 is a
   reasonable, still-conservative starting point) — and treat that number
   as provisional, not final. Instrument tool-call depth from day one in
   production, and revisit the limit after 2-4 weeks of real traffic using
   the same 95th/99th-percentile-plus-margin approach the lesson's
   go-deeper box describes for an established agent. A provisional
   conservative limit, explicitly revisited against real data once it
   exists, is the right answer when no baseline exists yet — not guessing
   a permanent number up front.
4. **Read-only surfaces still need bounding:** Yes — the absence of
   tool-calling access removes the tool-call-depth and egress-allowlist
   need specifically, but every surface, tool-calling or not, still needs
   a per-session cost ceiling. A read-only RAG surface can still run up
   real cost through an unusually long conversation with a growing context
   window (the same accumulating-history mechanism from Session 11.5's
   incident, without any tool calls involved at all) — a per-session
   dollar ceiling at the gateway layer is a cheap, general-purpose backstop
   worth applying to every surface regardless of whether it has tools,
   not just the two that do.
