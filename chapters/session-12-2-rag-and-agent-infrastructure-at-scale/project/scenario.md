# Scenario: Scaling `lumen-support`'s RAG Architecture to Five Surfaces

`lumen-support`'s support chatbot — the one that lived through this
session's 23-day `billing` staleness incident — was the company's first
production RAG surface. It's no longer the only one. Four more product
surfaces have been built on top of the same underlying vector-DB
infrastructure and the same shared LLM gateway, and platform engineering
has been asked to design the reindexing, confidence-threshold, and
agent-bounding policy that governs all five going forward — not
one-off, per-surface decisions made independently by whichever team
shipped each surface, which is how the `billing` incident's blind spot
happened in the first place.

## What exists today

Read `rag-surfaces-baseline.json` in full. Five surfaces share one vector-DB
cluster and one LLM gateway:

- **`support-chatbot`** — the original surface. Customer-facing, high
  daily query volume, medium latency sensitivity, no tool-calling access.
  Directly quotes billing and refund amounts to customers — this is the
  surface that had the 23-day `billing` staleness incident.
- **`sales-assistant`** — internal, used live by sales reps mid-call.
  High latency sensitivity (a slow answer during a live call is a real
  problem), and it has tool-calling access to look up and update CRM
  records.
- **`internal-kb-search`** — internal search over engineering docs and HR
  policy, low query volume, low latency sensitivity, no tool-calling
  access, low criticality (internal-only audience, no customer or
  financial exposure).
- **`onboarding-agent`** — walks new customers through account setup.
  Has tool-calling access to an account-provisioning API and the internal
  ticketing system — meaning it can *write*, not just read, account
  state.
- **`legal-research-assistant`** — internal tool for the legal team, low
  query volume, no tool-calling access, but the subject matter (contract
  language, compliance policy) carries real downstream risk if a
  low-confidence answer is trusted without review.

## Why one uniform policy won't work

`lumen-support`'s original incident happened partly because there was no
explicit freshness-SLA discipline at all — but even if there had been, a
single 24-hour SLA and a single confidence threshold applied identically
across all five of these surfaces would be the wrong design. A
low-latency-sensitivity internal search tool with 300 queries/day doesn't
need the same reindex cadence as a customer-facing chatbot quoting dollar
amounts 4,200 times a day. Two of the five surfaces have tool-calling
access with real side effects (CRM writes, account provisioning, ticket
creation) — the other three are read-only. Treating all five identically
either over-invests in reindexing/monitoring infrastructure for
surfaces that don't need it, or under-invests in the surfaces that do,
and it's exactly this kind of blanket-policy shortcut that let
`billing`'s staleness go undetected for 23 days in the first place.

## The task

Design a reindexing cadence and ownership model, a confidence-threshold-
and-escalation policy, and an agent tool-call/cost-ceiling policy for the
two tool-calling surfaces — grounded specifically in this baseline's five
surfaces' real differences in criticality, latency sensitivity, query
volume, and tool access, not a single uniform policy applied everywhere
by default.

## Core path vs. Pro path in this session

The Core-path takeaway: given index metadata and a query log, a script
can flag stale collections, latency breaches, and confidence violations
for one surface. The Pro-path judgment: five surfaces sharing the same
infrastructure have genuinely different operational needs, and designing
a policy that's differentiated by actual criticality and risk — rather
than either one blanket policy or five completely independent,
uncoordinated ones — is the harder, real-world problem this project asks
you to reason through.
