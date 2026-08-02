#!/usr/bin/env python3
"""
Trace Bottleneck Finder -- Session 10.1, The Three Pillars -- reference solution.

Takes a single request's `trace.json` -- a flat list of spans across
multiple services -- reconstructs the call tree, computes each span's
self time (its own duration minus time spent waiting on its direct
children), and reports which service is the actual bottleneck.

Run it:

    python trace_analyzer.py trace.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_call_tree(spans):
    tree = {}
    for span in spans:
        tree[span["span_id"]] = dict(span, children=[])

    for span in spans:
        parent_id = span.get("parent_span_id")
        if parent_id is not None:
            tree[parent_id]["children"].append(span["span_id"])

    return tree


def compute_self_times(tree):
    self_times = {}
    for span_id, span in tree.items():
        children_duration = sum(tree[c]["duration_ms"] for c in span["children"])
        self_times[span_id] = span["duration_ms"] - children_duration
    return self_times


def find_bottleneck(tree, self_times):
    return max(self_times, key=lambda span_id: self_times[span_id])


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise skeleton.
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
