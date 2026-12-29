#!/usr/bin/env python3
"""
RAG Pipeline Health Check -- Session 12.2, RAG & Agent Infrastructure at Scale. (SOLUTION)

Takes index metadata (`index_metadata.json` -- per-collection doc counts,
`last_reindexed` timestamps, and freshness SLAs) and a query log
(`query_log.json` -- retrieval latency, confidence scores, and whether the
system answered), and produces:

  1. A list of stale collections.
  2. A list of retrieval latency budget breaches.
  3. A list of "answered anyway" queries -- low confidence, answered anyway.
  4. A combined report cross-referencing low-confidence answers against
     stale collections.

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


def find_stale_collections(collections, as_of):
    as_of_dt = parse_timestamp(as_of)
    stale = []
    for c in collections:
        last_reindexed_dt = parse_timestamp(c["last_reindexed"])
        hours_since = (as_of_dt - last_reindexed_dt).total_seconds() / 3600
        sla = c["freshness_sla_hours"]
        if hours_since > sla:
            stale.append({
                "collection": c["collection"],
                "hours_since_reindex": round(hours_since, 1),
                "freshness_sla_hours": sla,
                "hours_over_sla": round(hours_since - sla, 1),
            })
    return stale


def find_latency_budget_breaches(queries, latency_budget_ms):
    return [q for q in queries if q["retrieval_latency_ms"] > latency_budget_ms]


def find_low_confidence_answered(queries, min_confidence):
    return [
        q for q in queries
        if q["answered"] is True and q["confidence_score"] < min_confidence
    ]


def run_healthcheck(collections, queries, as_of, latency_budget_ms, min_confidence):
    stale_collections = find_stale_collections(collections, as_of)
    latency_breaches = find_latency_budget_breaches(queries, latency_budget_ms)
    low_confidence_answered = find_low_confidence_answered(queries, min_confidence)

    stale_names = {c["collection"] for c in stale_collections}
    compounding_risks = [
        q for q in low_confidence_answered if q["collection"] in stale_names
    ]

    return {
        "stale_collections": stale_collections,
        "latency_breaches": latency_breaches,
        "low_confidence_answered": low_confidence_answered,
        "compounding_risks": compounding_risks,
    }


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
