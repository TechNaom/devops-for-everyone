# Guardrail Worksheet: Platform-Level Fixes for Two Silent-Skew Incidents

Fill in every `___FILL_ME___` below with your own reasoning. Compare against
`guardrail-solution.md` once you've made a genuine attempt.

## Part 1 — Guardrails for Finding 1: training/serving skew

1. **What automated check** should run, and *when* (at training time, at
   serving deploy time, on a recurring schedule, or some combination), to
   catch a feature like `days_since_last_purchase` drifting the way it did
   — rule: ___FILL_ME___.
2. **What required metadata** would make this check possible at all — what
   does the platform need to know about a feature's computation logic (not
   just its statistical output) to catch a skew like this before it's been
   running in production for months — answer: ___FILL_ME___.
3. **What promotion gate**, if any, should block a model or a serving-path
   change from deploying based on this check's result — and should the gate
   apply to changes in the *training* pipeline, the *serving* pipeline, or
   both — answer: ___FILL_ME___.
4. Is a feature store (Part 2 of this session's lesson) alone sufficient to
   have prevented this specific incident, or does it also need an ongoing
   *monitoring* check like `skew_detector.py`, even after the feature store
   exists? Justify your answer — ___FILL_ME___.

## Part 2 — Guardrails for Finding 2: embedding-model-version mismatch

1. **What required metadata** does the vector-DB service need to track per
   indexed document (or per batch) to make a mismatch detectable at all —
   answer: ___FILL_ME___.
2. **What automated check**, running *where* (at query time, on a schedule,
   at index-time), would have caught this specific incident — where
   `batch-001` and `batch-002` were indexed with `embed-v2` and never
   re-indexed after the query-time model moved to `embed-v3` — answer:
   ___FILL_ME___.
3. When an embedding-model upgrade happens, should the platform **require**
   re-indexing all existing documents with the new model before allowing the
   new model to be used for queries, or is there a safer middle ground that
   doesn't require a potentially expensive full re-index before shipping the
   improved query-time model at all? Justify your choice — ___FILL_ME___.
4. Should a query embedded with a newer model version ever be allowed to
   search against documents indexed with an older version, with some kind of
   visible degradation warning, or should that comparison be blocked
   outright? What's the trade-off — ___FILL_ME___.

## Part 3 — Prioritization

AnswerCo's platform-engineering team has capacity to build a solid version
of *one* of these two guardrails well in the next quarter, and a rushed,
partial version of the other. They cannot do both well at once.

1. Which one would you build first, and why? Consider: which incident's
   blast radius was larger, which one is cheaper to build a first version
   of, which one is more likely to recur soon if left unaddressed, and
   whether solving one first makes the second easier or harder to build
   later — answer: ___FILL_ME___.
2. What would a deliberately **partial-but-safe** first version of the
   guardrail you're building *second* look like — something that doesn't
   fully solve the problem but meaningfully reduces the risk of a repeat
   incident while the full version is still being built — answer:
   ___FILL_ME___.
3. Both incidents took weeks to be *noticed*, even though the underlying
   data (the feature stats, the query/batch version metadata) existed the
   whole time. Independent of which guardrail gets built first, what's one
   change that would have shortened the *detection* time for both incidents
   — not preventing the root cause, just catching it sooner — answer:
   ___FILL_ME___.
