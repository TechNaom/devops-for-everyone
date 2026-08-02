#!/usr/bin/env python3
"""
Trace Bottleneck Finder -- Session 10.1, The Three Pillars.

Takes a single request's `trace.json` -- a flat list of spans, each one
service's contribution to one request's journey across multiple services
-- and answers the question metrics and logs structurally cannot answer
alone: for THIS one request, which service actually consumed the most
time, once you correctly subtract out the time it was just waiting on
its own downstream calls?

A span's `duration_ms` includes everything that happened underneath it
-- every child span's time is nested inside the parent's window, because
the parent was "in progress" (waiting on a downstream call) the whole
time its children were running. That means the longest-duration span in
the raw list is almost always the root span, or some other span high up
in the tree -- NOT the actual bottleneck. The real bottleneck is whichever
service has the highest SELF time: its own duration, minus the total
duration of its direct children, since that's the fraction of its window
that service actually spent doing its own work rather than waiting on
someone else.

Run it:

    python trace_analyzer.py trace.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: build_call_tree
#
# `spans` is the list of span dicts from trace.json. Each span looks like:
#   {"span_id": "span-3", "service": "search-service", "start_time_ms": 30,
#    "duration_ms": 600, "parent_span_id": "span-1"}
#
# Build and return a dict mapping span_id -> span dict, where each span
# dict has one new key added: "children", a list of span_ids whose
# parent_span_id points at this span (in any order).
#
# The root span is the one whose "parent_span_id" is None -- it should
# end up with an empty "children" list if it has no children, same as any
# other leaf span.
#
# Hint: two passes over `spans` is the simplest approach --
#   1. build the dict with every span_id mapped to a copy of its span
#      dict, plus "children": [].
#   2. walk the spans again; for every span with a non-None
#      parent_span_id, append its span_id to its parent's "children" list.
# ---------------------------------------------------------------------------
def build_call_tree(spans):
    raise NotImplementedError("TODO 1: implement build_call_tree")


# ---------------------------------------------------------------------------
# TODO 2: compute_self_times
#
# `tree` is the dict returned by build_call_tree (span_id -> span dict
# with a "children" list of span_ids).
#
# Return a new dict mapping span_id -> self_time_ms, where:
#
#   self_time_ms(span) = span["duration_ms"] - sum of
#                         tree[child_id]["duration_ms"] for every
#                         child_id in span["children"]
#
# IMPORTANT: subtract the children's own duration_ms (their full window,
# including THEIR descendants) -- do not subtract the children's
# self-times. A parent's window is only "free" of a child for exactly as
# long as that child's span reports it was running; what the child did
# internally doesn't change how much of the parent's window it occupied.
#
# A span with no children has self_time_ms equal to its own duration_ms
# (it did all of its own work, waiting on nothing downstream).
#
# Hint: this doesn't need to be recursive -- you can compute every span's
# self_time_ms independently with one pass over `tree`, since the formula
# only ever looks at a span and its DIRECT children's duration_ms.
# ---------------------------------------------------------------------------
def compute_self_times(tree):
    raise NotImplementedError("TODO 2: implement compute_self_times")


# ---------------------------------------------------------------------------
# TODO 3: find_bottleneck
#
# `tree` is the dict from build_call_tree. `self_times` is the dict from
# compute_self_times (span_id -> self_time_ms).
#
# Return the span_id with the HIGHEST self_time_ms -- that's the real
# bottleneck: the one service that actually consumed the most time doing
# its own work, as opposed to just waiting on a downstream call.
#
# This is deliberately NOT the same question as "which span has the
# longest duration_ms in the raw list" (that's almost always a span near
# the root, since its duration includes everything nested under it) and
# NOT the same question as "which span is deepest in the call tree"
# (a deep span can still be fast -- see shard-lookup in trace.json, which
# is the deepest span but a tiny sliver of the total request time).
#
# Hint: max() with a key function over self_times.items() does this in
# one line, but write it however's clearest to you.
# ---------------------------------------------------------------------------
def find_bottleneck(tree, self_times):
    raise NotImplementedError("TODO 3: implement find_bottleneck")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def find_root(tree):
    for span_id, span in tree.items():
        if span.get("parent_span_id") is None:
            return span_id
    raise ValueError("no root span found (no span has parent_span_id == null)")


def print_tree(tree, self_times, span_id, total_duration_ms, depth=0):
    span = tree[span_id]
    self_ms = self_times[span_id]
    pct = (self_ms / total_duration_ms) * 100 if total_duration_ms else 0
    indent = "  " * depth
    print(f"{indent}{span['service']:<20} duration={span['duration_ms']:>5}ms  "
          f"self={self_ms:>5}ms  ({pct:4.1f}% of total)")
    for child_id in span["children"]:
        print_tree(tree, self_times, child_id, total_duration_ms, depth + 1)


def main():
    if len(sys.argv) != 2:
        print("Usage: python trace_analyzer.py <trace.json>")
        return 1

    data = load_json(sys.argv[1])
    spans = data["spans"]

    tree = build_call_tree(spans)
    self_times = compute_self_times(tree)
    root_id = find_root(tree)
    total_duration_ms = tree[root_id]["duration_ms"]

    print(f"Trace: {data.get('trace_id', 'unknown')}")
    print(f"Total request duration: {total_duration_ms}ms")
    print()
    print("Call tree (indented by depth, self-time annotated):")
    print("=====================================================")
    print_tree(tree, self_times, root_id, total_duration_ms)

    bottleneck_id = find_bottleneck(tree, self_times)
    bottleneck = tree[bottleneck_id]
    bottleneck_self = self_times[bottleneck_id]
    bottleneck_pct = (bottleneck_self / total_duration_ms) * 100 if total_duration_ms else 0

    print()
    print("Bottleneck verdict")
    print("===================")
    print(f"Service:    {bottleneck['service']}")
    print(f"Self time:  {bottleneck_self}ms ({bottleneck_pct:.1f}% of total request time)")
    print(f"(this is the service that actually consumed the most time doing "
          f"its own work -- not necessarily the deepest span, and not "
          f"necessarily the one with the longest raw duration_ms.)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
