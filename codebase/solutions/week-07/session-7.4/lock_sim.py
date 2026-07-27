#!/usr/bin/env python3
"""
State-Locking Simulator -- Session 7.4, State Management at Scale.
Reference solution.

See the exercise scaffold at
codebase/exercises/week-07/session-7.4/lock_sim.py for the full
docstring explaining what this simulates and why.

Run it:

    python lock_sim.py attempts.json
"""

import argparse
import json
import sys
from collections import defaultdict


def load_attempts(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [dict(a) for a in data["attempts"]]


def intervals_overlap(start_a, dur_a, start_b, dur_b):
    """True if [start_a, start_a+dur_a) and [start_b, start_b+dur_b) overlap."""
    end_a = start_a + dur_a
    end_b = start_b + dur_b
    return start_a < end_b and start_b < end_a


def simulate_locking(attempts):
    """
    Discrete-event state-locking simulation.

    Each state_key gets its own independent lock and timeline -- an apply
    against "dev/app" never blocks, and is never blocked by, an apply
    against "prod/network".
    """
    by_key = defaultdict(list)
    for a in attempts:
        by_key[a["state_key"]].append(a)

    timelines = {}
    collisions = {}

    for state_key, key_attempts in by_key.items():
        ordered = sorted(key_attempts, key=lambda a: (a["start_time_ms"], a["id"]))

        key_free_at = 0
        timeline = []
        for a in ordered:
            acquired_at_ms = max(a["start_time_ms"], key_free_at)
            wait_ms = acquired_at_ms - a["start_time_ms"]
            released_at_ms = acquired_at_ms + a["duration_ms"]
            status = "acquired immediately" if wait_ms == 0 else "blocked, then acquired"

            a["acquired_at_ms"] = acquired_at_ms
            a["wait_ms"] = wait_ms
            a["released_at_ms"] = released_at_ms
            a["status"] = status

            key_free_at = released_at_ms
            timeline.append(a)

        timelines[state_key] = timeline

        # Would-be collisions if locking didn't exist at all: pairs whose
        # ORIGINAL [start_time_ms, start_time_ms + duration_ms) windows
        # overlap, checked over every pair in this state_key's group.
        key_collisions = []
        for i in range(len(ordered)):
            for j in range(i + 1, len(ordered)):
                a, b = ordered[i], ordered[j]
                if intervals_overlap(
                    a["start_time_ms"], a["duration_ms"],
                    b["start_time_ms"], b["duration_ms"],
                ):
                    key_collisions.append((a["id"], b["id"]))
        collisions[state_key] = key_collisions

    return {"timelines": timelines, "collisions": collisions}


def print_report(result):
    """Already implemented -- nothing to change here."""
    timelines = result["timelines"]
    collisions = result["collisions"]

    total_attempts = 0
    total_blocked = 0
    total_wait_ms = 0
    total_collisions = 0

    for state_key in sorted(timelines.keys()):
        attempts = timelines[state_key]
        print(f"=== state_key: {state_key} ===")
        for a in attempts:
            total_attempts += 1
            if a["wait_ms"] > 0:
                total_blocked += 1
            total_wait_ms += a["wait_ms"]
            print(
                f"  id={a['id']:<2} user={a['user']:<8} "
                f"start={a['start_time_ms']:>4}ms  dur={a['duration_ms']:>3}ms  "
                f"acquired={a['acquired_at_ms']:>4}ms  "
                f"released={a['released_at_ms']:>4}ms  "
                f"wait={a['wait_ms']:>3}ms  [{a['status']}]"
            )
        key_collisions = collisions.get(state_key, [])
        total_collisions += len(key_collisions)
        if key_collisions:
            pairs = ", ".join(f"(id {a} vs id {b})" for a, b in key_collisions)
            print(f"  would-be collisions without locking: {pairs}")
        else:
            print("  would-be collisions without locking: none")
        print()

    print("=== summary ===")
    print(f"  total attempts:              {total_attempts}")
    print(f"  attempts blocked (waited):   {total_blocked}")
    print(f"  total wait time across all:  {total_wait_ms}ms")
    print(f"  collisions locking prevented: {total_collisions}")


def main():
    parser = argparse.ArgumentParser(description="State-locking simulator")
    parser.add_argument("attempts_file", help="Path to an attempts.json file")
    args = parser.parse_args()

    attempts = load_attempts(args.attempts_file)
    print(f"Loaded {len(attempts)} apply attempts\n")

    result = simulate_locking(attempts)
    print_report(result)


if __name__ == "__main__":
    sys.exit(main())
