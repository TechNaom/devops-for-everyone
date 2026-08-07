# Project README: RAG & Agent Infrastructure Across Five Surfaces

## Files

- `rag-surfaces-baseline.json` — the fixture: five surfaces sharing one
  vector-DB cluster and one LLM gateway, each with its own collections,
  query volume, latency sensitivity, criticality, and whether it has
  tool-calling access. Read this first.
- `scenario.md` — why `lumen-support`'s post-incident single-surface fixes
  don't automatically scale to five surfaces, and what the task actually
  asks you to design.
- `rag-scaling-worksheet.md` — the file you complete: reindexing cadence
  and ownership (Part 1), confidence-threshold and escalation policy by
  criticality (Part 2), and agent tool-call/cost-ceiling policy for the
  two tool-calling surfaces (Part 3).
- `rag-scaling-solution.md` — full reasoning and a model plan, once you've
  made a genuine attempt at the worksheet.

## How to work through it

1. Read `rag-surfaces-baseline.json` in full — note which collections are
   shared across multiple surfaces (`product` in particular), which two
   surfaces have tool-calling access, and how differently the five
   surfaces' criticality and latency sensitivity actually look.
2. Read `scenario.md` for the framing.
3. Fill in every `___FILL_ME___` in `rag-scaling-worksheet.md`.
4. Compare against `rag-scaling-solution.md` — it's full reasoning, not
   just a checklist, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Why this project matters

Fixing `lumen-support`'s one stale `billing` collection — the Core
exercise — is real, valuable work. This project asks for something
harder: designing a policy that scales across five surfaces with
genuinely different criticality, latency needs, and tool access, sharing
the same underlying infrastructure. Getting the differentiation right
(a customer-facing surface quoting dollar amounts needs a tighter
freshness SLA and a stricter confidence threshold than an internal
search tool; a surface with write-access tool calls needs tighter bounds
than a read-only one) rather than either one uniform policy or five
uncoordinated ones is exactly the architect-level judgment that prevents
the *next* `lumen-support`-style incident from happening on a different
surface, for a different reason, because nobody thought to differentiate
the policy in the first place.
