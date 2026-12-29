#!/usr/bin/env python3
"""
RAG Pipeline Health Check -- Session 12.2, RAG & Agent Infrastructure at Scale.

Takes index metadata (`index_metadata.json` -- per-collection doc counts,
`last_reindexed` timestamps, and freshness SLAs) and a query log
(`query_log.json` -- retrieval latency, confidence scores, and whether the
system answered), and produces:

  1. A list of stale collections -- ones whose index hasn't been rebuilt
     within their own freshness SLA, the exact `lumen-support`-style bug
     that let a chatbot answer 340 billing queries from a 23-day-stale
     index with no drop in confidence.
  2. A list of retrieval latency budget breaches.
  3. A list of "answered anyway" queries -- ones where the system generated
     an answer despite retrieval confidence below the policy's minimum,
     the exact judgment call Sub-topic 2 of the lesson names explicitly:
     answer anyway vs. escalate/refuse.
  4. A combined health-check report cross-referencing low-confidence
     answers against stale collections -- because a stale index can still
     return HIGH-confidence-scored chunks that are simply wrong, so
     "low confidence" and "stale index" are two independent risk signals,
     not one signal that implies the other.

This is Sub-topics 2 and 3 of Session 12.2 made concrete: nothing about a
stale index or a low-confidence retrieval changes how fluently or
confidently the model writes its answer. The only way to catch either is
to check the specific signal -- freshness timestamps, confidence scores --
because the chatbot's output alone will never tell you.

Run it:

    python rag_pipeline_healthcheck.py index_metadata.json query_log.json
"""

import json
import sys
from datetime import datetime


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_timestamp(ts):
    """Parse an ISO-8601 timestamp (with trailing 'Z') into a datetime."""
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


# ---------------------------------------------------------------------------
# TODO 1: find_stale_collections
#
# `collections` is the list of collection dicts from index_metadata.json,
# each with "collection", "doc_count", "last_reindexed", "source_hash",
# and "freshness_sla_hours".
# `as_of` is an ISO-8601 timestamp string (the "as_of" field from
# index_metadata.json) -- treat this as "now" for the freshness check.
#
# For each collection, compute how many hours have passed between its
# "last_reindexed" timestamp and `as_of` (use parse_timestamp() on both,
# then subtract and convert the resulting timedelta to hours).
#
# Return a list of dicts, one per STALE collection (hours_since_reindex >
# freshness_sla_hours), each with:
#   {"collection": ..., "hours_since_reindex": <float, rounded to 1 decimal>,
#    "freshness_sla_hours": ..., "hours_over_sla": <float, rounded to 1 decimal>}
#
# A collection within its SLA should NOT appear in the returned list.
# ---------------------------------------------------------------------------
def find_stale_collections(collections, as_of):
    raise NotImplementedError("TODO 1: implement find_stale_collections")


# ---------------------------------------------------------------------------
# TODO 2: find_latency_budget_breaches
#
# `queries` is the list of query dicts from query_log.json's "queries" key.
# `latency_budget_ms` is an int/float threshold (from query_log.json's
# "policy" -> "latency_budget_ms").
#
# Return a list of query dicts (the full original dict, unmodified) for
# every query whose "retrieval_latency_ms" is GREATER than
# `latency_budget_ms`.
# ---------------------------------------------------------------------------
def find_latency_budget_breaches(queries, latency_budget_ms):
    raise NotImplementedError("TODO 2: implement find_latency_budget_breaches")


# ---------------------------------------------------------------------------
# TODO 3: find_low_confidence_answered
#
# `queries` is the list of query dicts from query_log.json's "queries" key.
# `min_confidence` is a float threshold (from query_log.json's "policy" ->
# "min_confidence").
#
# Return a list of query dicts (the full original dict, unmodified) for
# every query where "answered" is True AND "confidence_score" is LESS
# THAN `min_confidence` -- this is the exact "answer anyway" bug the
# lesson's Sub-topic 2 names: the system generated a response despite not
# being confident enough in what it retrieved, instead of escalating or
# refusing.
#
# A query with low confidence that was NOT answered (the system correctly
# escalated/refused) should NOT appear in the returned list.
# ---------------------------------------------------------------------------
def find_low_confidence_answered(queries, min_confidence):
    raise NotImplementedError("TODO 3: implement find_low_confidence_answered")


# ---------------------------------------------------------------------------
# TODO 4: run_healthcheck
#
# `collections` is the list of collection dicts from index_metadata.json.
# `queries` is the list of query dicts from query_log.json.
# `as_of` is the ISO-8601 "as_of" timestamp string from index_metadata.json.
# `latency_budget_ms` and `min_confidence` come from query_log.json's
# "policy" section.
#
# Call find_stale_collections(), find_latency_budget_breaches(), and
# find_low_confidence_answered() (TODOs 1-3), then build and return a
# report dict:
#
#   {
#     "stale_collections": <result of find_stale_collections()>,
#     "latency_breaches": <result of find_latency_budget_breaches()>,
#     "low_confidence_answered": <result of find_low_confidence_answered()>,
#     "compounding_risks": <see below>,
#   }
#
# "compounding_risks" is the cross-reference this exercise is really
# testing: build a set of collection names that are stale (from
# find_stale_collections()'s result), then filter
# find_low_confidence_answered()'s result down to only the queries whose
# "collection" is IN that stale set -- these are queries that were BOTH
# answered despite low confidence AND retrieved from a stale index, the
# highest-risk combination in the whole report. Return this as a list of
# query dicts (same shape as find_low_confidence_answered()'s output).
#
# Note: a query can be a "low_confidence_answered" risk on a perfectly
# FRESH collection too (low confidence doesn't require staleness) -- don't
# assume every low-confidence-answered query belongs in compounding_risks.
# ---------------------------------------------------------------------------
def run_healthcheck(collections, queries, as_of, latency_budget_ms, min_confidence):
    raise NotImplementedError("TODO 4: implement run_healthcheck")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(report):
    print("RAG Pipeline Health Check")
    print("==========================")

    print(f"\nStale collections ({len(report['stale_collections'])}):")
    if not report["stale_collections"]:
        print("  (none -- every collection is within its freshness SLA)")
    for c in report["stale_collections"]:
        print(f"  - {c['collection']:<10} last reindexed {c['hours_since_reindex']:.1f}h ago "
              f"(SLA {c['freshness_sla_hours']}h, {c['hours_over_sla']:.1f}h over)")

    print(f"\nRetrieval latency budget breaches ({len(report['latency_breaches'])}):")
    if not report["latency_breaches"]:
        print("  (none -- every query was within the latency budget)")
    for q in report["latency_breaches"]:
        print(f"  - {q['query_id']} ({q['collection']}): {q['retrieval_latency_ms']}ms")

    print(f"\nLow-confidence queries answered anyway ({len(report['low_confidence_answered'])}):")
    if not report["low_confidence_answered"]:
        print("  (none -- every low-confidence query correctly escalated or refused)")
    for q in report["low_confidence_answered"]:
        print(f"  - {q['query_id']} ({q['collection']}): confidence={q['confidence_score']}")

    print(f"\nCompounding risks -- low confidence AND stale collection ({len(report['compounding_risks'])}):")
    if not report["compounding_risks"]:
        print("  (none)")
    for q in report["compounding_risks"]:
        print(f"  - {q['query_id']} ({q['collection']}): confidence={q['confidence_score']} "
              f"-- answered from a collection that is ALSO stale")

    print("\n==========================")
    if report["compounding_risks"]:
        print("VERDICT: compounding risk found -- a low-confidence answer was")
        print("served from a collection that is also past its freshness SLA.")
        print("This is precisely how a lumen-support-style incident starts.")
    elif report["stale_collections"] or report["low_confidence_answered"] or report["latency_breaches"]:
        print("VERDICT: issues found, but no single query combines a stale")
        print("collection with a low-confidence answer-anyway response.")
    else:
        print("VERDICT: healthy -- no staleness, latency, or confidence issues found.")


def main():
    if len(sys.argv) != 3:
        print("Usage: python rag_pipeline_healthcheck.py <index_metadata.json> <query_log.json>")
        return 1

    index_metadata = load_json(sys.argv[1])
    query_log = load_json(sys.argv[2])

    collections = index_metadata["collections"]
    as_of = index_metadata["as_of"]
    queries = query_log["queries"]
    latency_budget_ms = query_log["policy"]["latency_budget_ms"]
    min_confidence = query_log["policy"]["min_confidence"]

    report = run_healthcheck(collections, queries, as_of, latency_budget_ms, min_confidence)
    print_report(report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
