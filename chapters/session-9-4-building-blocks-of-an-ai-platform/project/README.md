# Project README: Platform-Level Guardrails for Two Silent-Skew Incidents

## Files

- `scenario.md` — AnswerCo's two incidents: a training/serving skew finding
  in a recommendation model, and an embedding-model-version mismatch in a
  support-doc RAG search. Read this first.
- `recsys_training_feature_stats.json` / `recsys_serving_feature_stats.json`
  — the same feature-statistics data from this session's Core exercise,
  reused here as the evidence for Finding 1.
- `skew_detector.py` — the Core exercise's reference solution, copied here
  so you can run it directly against this project's own data.
- `vector_index_manifest.json` — which embedding-model version indexed each
  batch of documents, for Finding 2.
- `query_sample_log.json` — a sample of real queries, their embedding-model
  version, which indexed batch their top result came from, and whether a
  human flagged the result as bad — the evidence for Finding 2.
- `guardrail-worksheet.md` — the file you complete: design guardrails for
  each finding, then prioritize which to build first.
- `guardrail-solution.md` — full reasoning, once you've made a genuine
  attempt at the worksheet.

## Sample output

```
$ python skew_detector.py recsys_training_feature_stats.json recsys_serving_feature_stats.json
...
Summary
-------
LIKELY_SKEW (1): days_since_last_purchase
EXPECTED_VARIANCE (2): cart_abandon_rate, num_orders_30d
STABLE (2): avg_order_value_30d, discount_used_rate
```

For Finding 2, no script is needed — `scenario.md`'s two tables show the
pattern directly: every query flagged as a bad result had its top result
come from a document batch indexed with a *different* embedding-model
version than the query itself. Every query that matched a same-version
batch was fine.

## How to work through it

1. Run `skew_detector.py` yourself against the given recsys files and
   confirm the `LIKELY_SKEW` finding.
2. Read `scenario.md` in full, including both evidence tables for Finding 2.
3. Fill in every `___FILL_ME___` in `guardrail-worksheet.md` — guardrails
   for each finding (Parts 1–2), then prioritization (Part 3).
4. Compare against `guardrail-solution.md` — it's full reasoning, not just
   a checklist, and the comparison itself (where did your reasoning agree
   or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile skew_detector.py
python skew_detector.py recsys_training_feature_stats.json recsys_serving_feature_stats.json
python -c "import json; json.load(open('vector_index_manifest.json')); json.load(open('query_sample_log.json'))"
```
