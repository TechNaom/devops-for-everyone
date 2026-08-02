# Scenario: Two Silent-Skew Incidents at AnswerCo, Two Weeks Apart

AnswerCo runs two AI-powered features, built by two different teams, with no
platform-level AI infrastructure between them — each team built its own
feature pipeline and its own retrieval stack independently. In the same
month, both teams discover a quality regression that had been silently
happening for weeks, and both discoveries follow the identical pattern this
session's lesson describes: nothing threw an error, nothing failed a health
check, and the only reason either team found the problem was a person
manually comparing values side by side that should have matched and didn't.

## Finding 1: The recommendation model (training/serving skew)

The recommendations team's model degraded gradually over several weeks.
Click-through rate on recommended items drifted down slowly enough that no
single day's dashboard ever looked alarming — it just kept being a little
worse than the week before, until enough weeks had passed that someone
finally asked why. Investigating, an engineer pulled the model's feature
values as computed by the training pipeline and by the live serving path,
for the same set of real users, and compared them side by side.

You can reproduce exactly what they found:

```
python skew_detector.py recsys_training_feature_stats.json recsys_serving_feature_stats.json
```

`days_since_last_purchase` comes back `LIKELY_SKEW` — an 18%+ shift in mean
value and a null rate that jumped from 0.5% to 4.1%. The root cause, once
found: a performance refactor of the live serving path three months earlier
dropped a local-timezone conversion step the offline training pipeline still
performs, so the same feature name has meant two subtly different things
ever since — and nothing in either pipeline was ever built to notice.

## Finding 2: The support-doc search (embedding-model-version mismatch)

Separately, the support team's RAG-based doc search started returning
noticeably worse results for a subset of queries — the right answer existing
somewhere in the indexed documentation, but the system retrieving something
unrelated instead. Support agents started complaining that "search feels
broken" without anyone being able to pin down why, because most queries
still worked fine.

`vector_index_manifest.json` records every batch of documents the system has
indexed, and which embedding-model version was used to embed them at index
time:

| Batch | Indexed | Embedding model | Docs |
|---|---|---|---|
| `batch-001` | 2026-05-01 | `embed-v2` | 1,450 |
| `batch-002` | 2026-06-15 | `embed-v2` | 320 |
| `batch-003` | 2026-07-20 | `embed-v3` | 890 |

On 2026-07-20, the team upgraded the *query-time* embedding model to
`embed-v3` — for better retrieval quality on new queries — without
re-indexing `batch-001` and `batch-002`, which are still embedded with
`embed-v2`. `query_sample_log.json` records a sample of real queries since
that date, which embedding-model version embedded each one, which indexed
batch its top result came from, and whether a human flagged the result as
bad:

| Query | Embed version (query) | Top result from | Flagged bad |
|---|---|---|---|
| q-101 | embed-v3 | batch-001 (embed-v2) | **true** |
| q-102 | embed-v3 | batch-003 (embed-v3) | false |
| q-103 | embed-v3 | batch-002 (embed-v2) | **true** |
| q-104 | embed-v3 | batch-003 (embed-v3) | false |
| q-105 | embed-v3 | batch-001 (embed-v2) | **true** |
| q-106 | embed-v3 | batch-003 (embed-v3) | false |

The pattern is exact: every flagged-bad query's top result came from a batch
indexed with a *different* embedding-model version than the query itself.
Every query that matched a same-version batch was fine. The similarity
search never errored on any of these — it happily returned a "closest"
document every time, ranked with total confidence, comparing vectors from
two different, incompatible embedding spaces.

## The task

Both incidents share the same underlying shape — two independently
maintained computations of "the same thing" (a feature value, an embedding
vector) drifted apart silently, and nothing in either system was designed to
notice. Your job is not to write more detection code — `skew_detector.py`
already exists, and the query-log comparison above is straightforward once
someone thinks to run it. Your job is to design the **platform-level
guardrails** — automated checks, required metadata, and promotion/index
gates — that should have caught each finding *before* it reached production
and ran silently for weeks, and to decide which one AnswerCo's
platform-engineering team should build first, given that they can't build
both immediately.
