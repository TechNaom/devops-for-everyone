# Project README: Choosing a Deployment Strategy Across a Real Service Fleet

## Files

- `scenario.md` — the six-service fleet and their profiles, including the
  deliberately similar-looking-but-different pair (`chat-assistant-svc`
  and `fraud-scoring-svc`) and the shared-cache case
  (`session-cache-svc`) that neither rolling nor canary handles well.
  Read this first.
- `policy-worksheet.md` — the file you complete: assign a strategy to each
  of the six services, then work through the harder reasoning questions
  about the GPU pair and the shared-cache service.
- `policy-solution.md` — full reasoning and a model set of assignments,
  once you've made a genuine attempt at the worksheet.

## How to work through it

1. Read `scenario.md` in full, including all six services in the table.
2. Fill in every `___FILL_ME___` in `policy-worksheet.md` — the
   per-service table (Part 1), the GPU-pair reasoning (Part 2), the
   shared-cache reasoning (Part 3), and the batch-job reasoning (Part 4).
3. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Why this project matters

Naming three deployment strategies and their trade-offs is Core-path
knowledge. Looking at `chat-assistant-svc` and `fraud-scoring-svc` — both
GPU-backed, both high-stakes — and correctly identifying that they land on
the same strategy for two *different* reasons (cross-request state for
one, decision-quality risk for the other) is the kind of judgment a rule
like "GPU means canary" would get right by luck, not by reasoning.
Recognizing that `session-cache-svc` needs blue-green specifically
*despite* not being a model or GPU-backed at all — because the risk is
shared mutable state, not compute cost — is the same skill applied to a
completely different kind of service. That transferable judgment, not a
memorized mapping from service type to strategy, is what this project is
built to teach.
