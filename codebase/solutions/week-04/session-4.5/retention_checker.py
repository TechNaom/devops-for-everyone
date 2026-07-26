#!/usr/bin/env python3
"""
Retention Policy Checker -- Session 4.5, Container Registries.
REFERENCE SOLUTION.

Simulates a small in-memory/file-based container registry (a JSON file of
tagged images) and decides which images a retention policy would KEEP vs.
DELETE. No real registry, network access, or third-party packages needed --
stdlib only.

Policy implemented (see the chapter for the full explanation):

  1. Tags matching a release pattern (semantic version, e.g. "1.4.2")
     -> KEEP INDEFINITELY.
  2. All other (non-release) tagged images pushed within RECENT_DAYS
     -> KEEP.
  3. Non-release tagged images older than RECENT_DAYS, grouped by branch
     -> KEEP only the most recent KEEP_LAST_N per branch; delete the rest.
  4. Untagged images (no tag at all)
     -> KEEP only if pushed within DANGLING_DAYS; delete otherwise.

Run it:

    python retention_checker.py registry_data.json
    python retention_checker.py registry_data.json --now 2026-07-26T00:00:00
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime

RECENT_DAYS = 30
KEEP_LAST_N = 3
DANGLING_DAYS = 7

# Matches semantic versions like 1.2.3, 10.0.0, 2.9.0 -- MAJOR.MINOR.PATCH,
# digits only, no leading "v".
RELEASE_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")


def is_release_tag(tag):
    """True if `tag` matches the semantic-version release pattern."""
    if tag is None:
        return False
    return bool(RELEASE_PATTERN.match(tag))


def days_since(pushed_at, now):
    """Whole days between `pushed_at` and `now` (now - pushed_at)."""
    return (now - pushed_at).days


def decide_non_release_recent(image, now, recent_days):
    """True (keep) if a non-release image was pushed within recent_days."""
    return days_since(image["pushed_at"], now) <= recent_days


def select_kept_per_branch(old_images, keep_last_n):
    """Return the set of digests to keep: the most recent keep_last_n."""
    newest_first = sorted(old_images, key=lambda i: i["pushed_at"], reverse=True)
    return {image["digest"] for image in newest_first[:keep_last_n]}


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise scaffold.
# ---------------------------------------------------------------------------

def load_registry(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    images = []
    for raw in data["images"]:
        images.append({
            "tag": raw["tag"],
            "digest": raw["digest"],
            "branch": raw["branch"],
            "pushed_at": datetime.fromisoformat(raw["pushed_at"]),
            "untagged": raw["untagged"],
        })
    return data.get("repo", "<unknown repo>"), data.get("reference_now"), images


def evaluate_policy(images, now, recent_days=RECENT_DAYS,
                     keep_last_n=KEEP_LAST_N, dangling_days=DANGLING_DAYS):
    """
    Returns a list of (image, keep: bool, reason: str) tuples, one per
    image in `images`, in a stable, readable order.
    """
    decisions = []

    release_images = []
    dangling_images = []
    non_release_by_branch = defaultdict(list)

    for image in images:
        if image["untagged"]:
            dangling_images.append(image)
        elif is_release_tag(image["tag"]):
            release_images.append(image)
        else:
            non_release_by_branch[image["branch"]].append(image)

    for image in release_images:
        decisions.append((image, True, "release tag -- kept indefinitely"))

    for image in dangling_images:
        age = days_since(image["pushed_at"], now)
        if age <= dangling_days:
            decisions.append((image, True,
                               f"untagged, {age}d old (<= {dangling_days}d dangling window)"))
        else:
            decisions.append((image, False,
                               f"untagged, {age}d old (> {dangling_days}d dangling window)"))

    for branch, branch_images in non_release_by_branch.items():
        recent, old = [], []
        for image in branch_images:
            if decide_non_release_recent(image, now, recent_days):
                recent.append(image)
            else:
                old.append(image)

        for image in recent:
            age = days_since(image["pushed_at"], now)
            decisions.append((image, True,
                               f"non-release, {age}d old (<= {recent_days}d recent window)"))

        kept_digests = select_kept_per_branch(old, keep_last_n)
        # Sort oldest-window images by recency for a readable report.
        old_sorted = sorted(old, key=lambda i: i["pushed_at"], reverse=True)
        for image in old_sorted:
            age = days_since(image["pushed_at"], now)
            if image["digest"] in kept_digests:
                decisions.append((image, True,
                                   f"non-release, {age}d old, branch '{branch}' "
                                   f"(within last {keep_last_n} kept per branch)"))
            else:
                decisions.append((image, False,
                                   f"non-release, {age}d old, branch '{branch}' "
                                   f"(older than last {keep_last_n} kept per branch)"))

    return decisions


def print_report(repo, decisions):
    print(f"Retention report for {repo}\n" + "=" * (22 + len(repo)))
    kept = sum(1 for _, keep, _ in decisions if keep)
    deleted = len(decisions) - kept
    for image, keep, reason in decisions:
        label = image["tag"] if image["tag"] else f"<untagged {image['digest']}>"
        verdict = "KEEP  " if keep else "DELETE"
        print(f"  [{verdict}] {label:<30} {reason}")
    print("-" * (22 + len(repo)))
    print(f"  Total: {len(decisions)}  |  Keep: {kept}  |  Delete: {deleted}")


def main():
    parser = argparse.ArgumentParser(description="Registry retention policy checker")
    parser.add_argument("registry_file", help="Path to a registry_data.json file")
    parser.add_argument("--now", help="ISO timestamp to treat as 'now' "
                                       "(defaults to the file's reference_now, then real now)")
    args = parser.parse_args()

    repo, reference_now, images = load_registry(args.registry_file)

    if args.now:
        now = datetime.fromisoformat(args.now)
    elif reference_now:
        now = datetime.fromisoformat(reference_now)
    else:
        now = datetime.now()

    decisions = evaluate_policy(images, now)
    print_report(repo, decisions)


if __name__ == "__main__":
    sys.exit(main())
