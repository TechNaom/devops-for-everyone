#!/usr/bin/env python3
"""
Exercise -- Session 7.4: State Management at Scale

State-Locking Simulator (Core-path exercise)

Goal: implement a simple state-locking algorithm -- given a sequence of
Terraform-style `apply` attempts (each with a user, a state key, a start
time, and a duration), determine which attempts acquire the lock
immediately, which get blocked waiting for another attempt's lock to
release, and what would have happened if locking did NOT exist at all
(which pairs of attempts would have collided).

No real Terraform backend (no S3, no DynamoDB, no Terraform Cloud) is
wired up for this exercise, and none is needed -- this is a pure,
deterministic discrete-event simulation over a fixed list of apply
attempts (see attempts.json), validated by simply running it with
`python`.

Run:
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
    """True if [start_a, start_a+dur_a) and [start_b, start_b+dur_b) overlap.
    Already implemented -- nothing to change here."""
    end_a = start_a + dur_a
    end_b = start_b + dur_b
    return start_a < end_b and start_b < end_a


def simulate_locking(attempts):
    """TODO (this is the exercise): implement the state-locking simulation.

    `attempts` is a list of dicts, each with at least:
      "id", "user", "state_key", "start_time_ms", "duration_ms"

    A real Terraform state lock is scoped to ONE state key (e.g. one S3
    key / one workspace's state file) -- an `apply` against "dev/app"
    never blocks, and is never blocked by, an `apply` against
    "prod/network". Each state_key therefore needs its OWN independent
    lock and its own timeline.

    Requirements:
      1. Group attempts by state_key.
      2. Within each state_key's group, process attempts in start_time_ms
         order (ties broken by "id", ascending) -- this is the order
         attempts actually arrived and requested the lock.
      3. Track a single `key_free_at` time per state_key, starting at 0.
         For each attempt, in order:
           - acquired_at_ms = max(start_time_ms, key_free_at)
             (an attempt can't acquire the lock before it even arrives,
              AND it can't acquire the lock before the previous holder
              released it)
           - wait_ms = acquired_at_ms - start_time_ms
             (how long this attempt sat blocked before acquiring; 0 means
              it acquired immediately with no wait at all)
           - released_at_ms = acquired_at_ms + duration_ms
           - status = "acquired immediately" if wait_ms == 0,
                      else "blocked, then acquired"
           - Advance key_free_at = released_at_ms before processing the
             next attempt in this state_key's group.
         Record all of acquired_at_ms / wait_ms / released_at_ms / status
         back onto each attempt's dict.
      4. Separately, for each state_key, compute which PAIRS of attempts
         would have collided if locking did not exist at all -- i.e.
         pairs whose ORIGINAL [start_time_ms, start_time_ms + duration_ms)
         windows overlap (use the provided `intervals_overlap` helper).
         Record these as a list of (id_a, id_b) tuples per state_key.

    Return a dict:
        {
          "timelines": { state_key: [attempt_dict, ...] (in acquired
                          order), ... },
          "collisions": { state_key: [(id_a, id_b), ...], ... }
        }
    """
    # TODO: implement this whole function.
    raise NotImplementedError("simulate_locking is not implemented yet")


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
