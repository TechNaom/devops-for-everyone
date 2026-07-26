#!/usr/bin/env python3
"""
Retention Policy Checker -- Session 4.5, Container Registries.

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


# ---------------------------------------------------------------------------
# TODO 1: is_release_tag
#
# Return True if `tag` matches the semantic-version release pattern
# (e.g. "1.4.2", "2.9.0"), False otherwise. `tag` may be None (untagged
# images) -- treat None as "not a release tag".
#
# Hint: RELEASE_PATTERN is already defined above; use RELEASE_PATTERN.match.
# ---------------------------------------------------------------------------
def is_release_tag(tag):
    raise NotImplementedError("TODO 1: implement is_release_tag")


# ---------------------------------------------------------------------------
# TODO 2: days_since
#
# Return how many whole days ago `pushed_at` was, relative to `now`, as an
# integer. Both arguments are `datetime` objects. E.g. if `now` is
# 2026-07-26 and `pushed_at` is 2026-07-24, return 2.
#
# Hint: subtracting two datetimes gives you a timedelta with a `.days`
# attribute.
# ---------------------------------------------------------------------------
def days_since(pushed_at, now):
    raise NotImplementedError("TODO 2: implement days_since")


# ---------------------------------------------------------------------------
# TODO 3: decide_non_release_recent
#
# `image` is a dict with at least a "pushed_at" key (a datetime object, already
# parsed for you by the time this is called). Return True (keep) if this
# non-release image was pushed within `recent_days` of `now` -- i.e.
# days_since(...) is less than or equal to recent_days. Return False
# otherwise.
# ---------------------------------------------------------------------------
def decide_non_release_recent(image, now, recent_days):
    raise NotImplementedError("TODO 3: implement decide_non_release_recent")


# ---------------------------------------------------------------------------
# TODO 4: select_kept_per_branch
#
# `old_images` is a list of image dicts (all belonging to ONE branch, all
# already confirmed non-release and older than the recent window), each with
# a "digest" and a "pushed_at" (datetime) key. Return a `set` of the
# `digest` strings that should be KEPT: the most recent `keep_last_n` images
# by `pushed_at`, newest first. Everything else in `old_images` should be
# considered for deletion.
#
# Hint: sort by pushed_at descending, then take the first keep_last_n.
# ---------------------------------------------------------------------------
def select_kept_per_branch(old_images, keep_last_n):
    raise NotImplementedError("TODO 4: implement select_kept_per_branch")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
