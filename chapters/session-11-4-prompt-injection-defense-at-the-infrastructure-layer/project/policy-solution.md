# Policy Solution: The Complete Infrastructure-Layer Defense Policy for AgentOps

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific configurations; what should match is
the *shape* of the reasoning: tool scoping should default to nothing and be
BLOCK by construction, egress and rate limits need per-agent configuration
and mostly deserve BLOCK/RATE_LIMIT rather than ALERT-only, and sandboxing
plus anomaly detection is the one control that can't be reduced to a single
threshold — it needs a baseline of "normal" behavior per agent instead.

## Part 1 — Control, configuration, and tier per incident

| Incident | Control | Configuration | Tier | Why |
|---|---|---|---|---|
| INC-1: recruiting agent bought ad credits | Tool-permission scoping | `recruiting-screener`'s tool grant limited to exactly `read_resume`, `summarize` — `make_purchase` and `send_email` removed entirely, since the agent's actual task never needed them | **BLOCK** (by construction — the tool simply isn't callable) | This is the highest-leverage control precisely because it doesn't need a threshold or a judgment call at all — once `make_purchase` isn't granted, there's no configuration decision left to get wrong for this specific attack. The failure here wasn't a missing threshold, it was a provisioning process that granted a tool nobody asked for. |
| INC-2: support agent emailed a competitor | Egress filtering | `send_email` on `ticket-responder` restricted to the domain of the current ticket's customer account, plus an internal allowlist for escalation — not "any valid address" | **BLOCK** | An egress violation on a data-carrying tool like `send_email` has no legitimate use case where the destination is genuinely unknown in advance — the recipient should always be derivable from the conversation context. Unlike a quality or drift signal, there's no ambiguity to reason through; a mismatch is definitionally wrong, so blocking outright (not just alerting) is the safe default. |
| INC-3: research agent ran up a 40,000-call API bill | Rate limiting | Per-agent, per-tool cap on the paid search API — e.g. 200 calls/hour with a hard ceiling of 500/day — configured per tool, not just per agent overall | **RATE_LIMIT**, escalating to **ALERT** once the cap is hit repeatedly in the same day | Unlike INC-1 and INC-2, there's a legitimate reason call volume varies — a genuinely complex research task might need more calls than a simple one — so an outright BLOCK on the first excess call risks breaking real work. A rate limit caps the damage (bounding cost exposure) without necessarily halting the agent's task entirely, while an alert on repeated cap-hits within a day flags the pattern for a human to actually look at, since hitting the cap even once is unusual enough to be worth a page, and hitting it repeatedly is close to certainly an injection-driven loop rather than genuine task complexity. |
| INC-4: code agent ran an untrusted fetched script | Sandboxing untrusted content sources + anomalous tool-call-pattern logging | Any `web_fetch` step processes returned content in an isolated execution context with no ability to invoke code-execution or file-system tools directly from that context; separately, a per-agent baseline of "which tool sequences this agent normally produces" flags a fetch-then-execute sequence it has never produced before | **BLOCK** on the sandbox boundary itself (fetched content literally cannot reach execution tools from inside the sandbox); **ALERT** on the anomalous-sequence detector, since a genuinely novel-but-legitimate task shape is possible and shouldn't be auto-blocked without a human glance | Sandboxing is a structural boundary like tool scoping — once fetched content can't reach code-execution tools at all, this specific attack has nowhere to go, independent of any threshold. The anomaly detector is different in kind: it's pattern-based, not structural, so it should surface for review rather than block outright, the same reasoning Session 10.4 applied to quality proxies that shouldn't page alone. |

## Part 2 — General rules

1. **Tool-permission scoping / default provisioning: the default grant
   should be nothing, not "everything, trimmed on request."** INC-1
   happened specifically because the shared template granted a wide tool
   set by default and relied on teams to voluntarily remove what they
   didn't need — which, unsurprisingly, nobody ever actually did. A
   default-deny provisioning process, where a team has to explicitly
   request and justify each tool an agent gets, inverts the incentive: the
   unused, dangerous tool is never there in the first place instead of
   being there until someone remembers to remove it. This is the same
   least-privilege argument Session 11.1 made generally, applied to AI
   agent tool grants specifically.
2. **Egress filtering: configure per-agent, and where possible
   per-conversation, not globally for the whole platform.** A single
   platform-wide allowlist would have to be so broad (every legitimate
   customer domain any agent might ever need to contact) that it would have
   done almost nothing to stop INC-2 — the competitor's domain would likely
   have looked just as plausible as any other unfamiliar customer domain
   on a huge global list. A per-conversation allowlist derived from context
   (the domain the current ticket/thread already belongs to) is much
   tighter and would have caught INC-2 directly, because the competitor's
   domain was never part of that specific conversation's context no matter
   how broad a global list might have needed to be.
3. **Rate limiting: cap per tool per agent, alert on repeated cap-hits, and
   treat it as both a security AND a cost control from the start.** INC-3
   went undetected for 30 days specifically because nothing was watching
   call volume live at all — the invoice was the only signal, arriving
   weeks after the fact, the same structural problem Session 10.4's
   token-cost chapter described for a different failure mode. A rate limit
   doesn't need to be adversarial to be useful; it needs to exist and be
   watched, with a low-friction cap that a legitimate task rarely brushes
   against and an injected loop blows through immediately.
4. **Sandboxing + anomalous tool-call-pattern logging: build a per-agent
   baseline of normal call sequences, and treat a shape change (not just a
   volume change) as its own alertable event.** INC-4's whole lesson is
   that no threshold-based check would have caught it — nothing about
   volume, destination, or tool identity was unusual; what was unusual was
   the *sequence*, an agent doing something structurally different from
   what it has ever done before. That requires the same kind of baseline
   comparison Session 10.4's drift monitoring used for input distributions,
   just applied to tool-call sequences instead of request content.

## Part 3 — Relationship to the application layer, and to Session 11.5

1. **The application-layer work was not worthless — its failure in every
   incident here is exactly the premise this chapter is built on, not a
   sign it shouldn't exist.** Application-layer defenses genuinely reduce
   how often an injection succeeds; they just can't reduce it to zero,
   because there's no structural boundary in natural language the way
   there is in SQL. The infra layer isn't a replacement for that work —
   it's what has to exist *because* that work is probabilistic and will
   sometimes fail, the same defense-in-depth relationship a firewall has to
   application-level input validation: neither one is "the real defense,"
   they're two different layers catching two different failure rates.
2. **A rate-limiting policy built to double as a FinOps control should
   report and alert on projected spend, not just call count.** A purely
   security-focused rate limit only needs to know "did this tool get called
   too many times." A FinOps-aware version of the same control should
   convert that count into an estimated dollar figure in near-real-time
   (calls × per-call cost) and alert on a spend-rate threshold specifically
   — e.g. "this agent is on pace to spend 5x its normal daily budget" —
   because a security-only framing might set the call-count cap high enough
   to avoid nuisance-blocking a legitimate burst, while a cost-aware version
   would want to know about that same burst well before it becomes a real
   line item, which is exactly the kind of per-request, live-tracked signal
   Session 11.5 builds on next.
