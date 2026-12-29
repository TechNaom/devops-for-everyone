# Solution: RAG Pipeline Health Check

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_stale_collections(collections, as_of)` | List of collections whose index is past its own freshness SLA | For each collection, computes hours between `last_reindexed` and `as_of`, flags it if that exceeds `freshness_sla_hours`. This is the exact signal that would have caught `lumen-support`'s 23-day-stale `billing` collection in under an hour. |
| `find_latency_budget_breaches(queries, latency_budget_ms)` | List of queries whose retrieval took longer than the policy's latency budget | A single filter over `retrieval_latency_ms > latency_budget_ms`. |
| `find_low_confidence_answered(queries, min_confidence)` | List of queries answered despite confidence below the policy's minimum | Filters for `answered is True AND confidence_score < min_confidence` — the exact "answer anyway" failure mode Sub-topic 2 of the lesson names: a query with low confidence that correctly escalated (`answered: false`) does **not** appear here. |
| `run_healthcheck(collections, queries, as_of, latency_budget_ms, min_confidence)` | The combined report, including `compounding_risks` | Calls the three functions above, then cross-references: builds the set of stale collection names, and filters `low_confidence_answered`'s result down to only the queries whose collection is also in that stale set. |

## Sample input / output

Given this repo's `index_metadata.json` (three collections, `as_of` set to
`2026-08-06T09:00:00Z`) and `query_log.json` (13 queries across the three
collections, policy `latency_budget_ms: 1200`, `min_confidence: 0.55`):

```
$ python rag_pipeline_healthcheck.py index_metadata.json query_log.json
RAG Pipeline Health Check
==========================

Stale collections (1):
  - billing    last reindexed 552.0h ago (SLA 24h, 528.0h over)

Retrieval latency budget breaches (1):
  - Q-005 (billing): 1450ms

Low-confidence queries answered anyway (2):
  - Q-003 (billing): confidence=0.41
  - Q-004 (billing): confidence=0.48

Compounding risks -- low confidence AND stale collection (2):
  - Q-003 (billing): confidence=0.41 -- answered from a collection that is ALSO stale
  - Q-004 (billing): confidence=0.48 -- answered from a collection that is ALSO stale

==========================
VERDICT: compounding risk found -- a low-confidence answer was
served from a collection that is also past its freshness SLA.
This is precisely how a lumen-support-style incident starts.
```

## Why the numbers come out the way they do

- **`billing` — stale, and it's not close.** `last_reindexed` is
  `2026-07-14T09:00:00Z`, and `as_of` is `2026-08-06T09:00:00Z` — exactly
  23 days, or 552 hours, against a 24-hour SLA. That's 528 hours over
  budget, the same 23-day gap the lesson's `lumen-support` story describes.
  `product` (reindexed ~6 hours before `as_of`) and `legal` (~6.75 hours
  before) are both comfortably inside the 24-hour SLA and don't appear in
  the stale list at all.
- **One latency breach, on the stale collection.** `Q-005` took 1,450ms
  against a 1,200ms budget. It's a real breach, but notice it's a
  *separate* signal from staleness or confidence — `Q-005`'s confidence
  score (0.88) is fine, and it isn't flagged as a low-confidence-answered
  or compounding risk. A slow retrieval and a wrong retrieval are
  different failure modes that happen to have both occurred on the same
  collection here.
- **Two "answer anyway" queries, `Q-003` and `Q-004`.** Both are on
  `billing`, both were answered (`answered: true`) despite confidence
  scores (0.41 and 0.48) below the 0.55 policy minimum. Contrast this with
  `Q-008` (`product`, confidence 0.35) and `Q-013` (`legal`, confidence
  0.52) — both are *also* below 0.55, but both have `answered: false`,
  meaning the system correctly escalated or refused instead of generating
  a low-confidence answer. `find_low_confidence_answered` only flags the
  ones that got answered anyway — refusing correctly is not a bug, and the
  function has to distinguish the two cases, not just filter on confidence
  alone.
- **Both low-confidence-answered queries are also compounding risks**,
  because both happen to be on `billing`, which is also the stale
  collection. This is the worst-case combination the report is built to
  surface: a low-confidence answer, served from an index that's also 23
  days out of date — exactly the shape of `lumen-support`'s incident, just
  caught by this script instead of by a customer escalation three weeks
  later.

## Wrong-but-plausible shortcuts (and why they're wrong)

**"Just check confidence, ignore whether the collection itself is stale —
low confidence would catch staleness anyway."** This is false, and it's
false in a specific, concrete way: a stale index doesn't return
*low*-confidence chunks, it returns whatever chunks best match the query
*within the stale data it has* — and the retrieval system's confidence
score measures how well a chunk matches the query's embedding, not whether
that chunk reflects current reality. A stale `billing` collection can
easily return a high-confidence match for "what's your refund policy,"
because the old refund policy document is still an excellent semantic
match for that query — it's just wrong, because it's the *pre-migration*
version. If this exercise's data had `Q-003` and `Q-004` scoring 0.90+
instead of 0.41/0.48, a confidence-only check would completely miss that
they were served from a 23-day-stale index — which is exactly why
`find_stale_collections` and `find_low_confidence_answered` are two
independent checks, cross-referenced by `run_healthcheck`, rather than one
check standing in for the other.

**"Just alert on `hours_since_reindex`, no need for a stated SLA per
collection — pick one global threshold, like 48 hours, for everything."**
This looks like a reasonable simplification, but it silently reintroduces
exactly the kind of blind spot this exercise is built to catch: different
collections can legitimately have different freshness requirements (a
fast-moving pricing/billing collection needs tighter freshness than a
slow-changing legal-terms collection that rarely updates), and a single
global threshold either over-alerts on collections that don't need
24-hour freshness or, worse, under-alerts on ones that do. `lumen-support`
stated a 24-hour SLA specifically for `billing` because billing policy
changes fast during a migration — a blanket 48-hour threshold would have
let this exact incident run for an extra day before even tripping the
(wrong) alert, and a blanket 7-day threshold, which might be entirely
reasonable for `legal`, would have let it run for nearly the full 23 days
regardless.

## Verifying this script and its data

```
python -m py_compile rag_pipeline_healthcheck.py
python rag_pipeline_healthcheck.py index_metadata.json query_log.json
```

Both commands were run against this solution to produce the output above
verbatim (using the given `index_metadata.json` and `query_log.json` from
the exercise directory).
