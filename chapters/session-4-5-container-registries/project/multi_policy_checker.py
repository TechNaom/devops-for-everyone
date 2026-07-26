#!/usr/bin/env python3
"""
Multi-Policy Retention Report -- Session 4.5 Project (Pro path).

Extends the Core exercise's single-policy retention checker to support
MULTIPLE NAMED POLICIES for different image classes in the same registry --
e.g. "release" images kept forever, "dev" images kept only 14 days -- and
produces a human-readable report of exactly what would be deleted and how
much storage would be reclaimed. This is the kind of report an architect
would actually attach to a change-approval ticket before running a cleanup
against a real production registry.

No real registry or network access needed -- stdlib only.

Run it:

    python multi_policy_checker.py registry_data_multi.json policies.json
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime

DEFAULT_RECENT_DAYS = 30
DEFAULT_KEEP_LAST_N = 3
DEFAULT_DANGLING_DAYS = 7


def days_since(pushed_at, now):
    return (now - pushed_at).days


# ---------------------------------------------------------------------------
# TODO 1: apply_keep_forever
#
# `images` is a list of image dicts belonging to ONE class whose policy has
# "keep_forever": true. Return a list of (image, keep, reason) tuples where
# EVERY image is kept (keep=True), with a reason string like
# "keep_forever policy -- kept indefinitely".
# ---------------------------------------------------------------------------
def apply_keep_forever(images):
    raise NotImplementedError("TODO 1: implement apply_keep_forever")


# ---------------------------------------------------------------------------
# TODO 2: partition_recent_and_old
#
# `images` is a list of tagged (non-dangling) image dicts belonging to ONE
# class, whose policy is NOT keep_forever. Split them into two lists:
# `recent` (pushed within `recent_days` of `now`) and `old` (everything
# else). Return the tuple (recent, old).
#
# Hint: use days_since(image["pushed_at"], now) <= recent_days.
# ---------------------------------------------------------------------------
def partition_recent_and_old(images, now, recent_days):
    raise NotImplementedError("TODO 2: implement partition_recent_and_old")


# ---------------------------------------------------------------------------
# TODO 3: select_kept_per_branch
#
# `old_images` is a list of image dicts for ONE branch, all already
# confirmed to be outside the recent window. Return the `set` of `digest`
# strings to KEEP: the most recent `keep_last_n` by `pushed_at`.
# ---------------------------------------------------------------------------
def select_kept_per_branch(old_images, keep_last_n):
    raise NotImplementedError("TODO 3: implement select_kept_per_branch")


# ---------------------------------------------------------------------------
# TODO 4: compute_reclaimed_mb
#
# `all_decisions` is a list of (image, keep, reason) tuples spanning EVERY
# class in the registry. Return the total `size_mb` summed across only the
# images where keep is False (i.e. the storage that would actually be
# reclaimed if this report's deletions were executed).
# ---------------------------------------------------------------------------
def compute_reclaimed_mb(all_decisions):
    raise NotImplementedError("TODO 4: implement compute_reclaimed_mb")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def format_size(total_mb):
    if total_mb >= 1024:
        return f"{total_mb / 1024:.2f} GB"
    return f"{total_mb} MB"


def load_registry(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    images = []
    for raw in data["images"]:
        images.append({
            "tag": raw["tag"],
            "digest": raw["digest"],
            "branch": raw["branch"],
            "image_class": raw["image_class"],
            "pushed_at": datetime.fromisoformat(raw["pushed_at"]),
            "untagged": raw["untagged"],
            "size_mb": raw["size_mb"],
        })
    return data.get("repo", "<unknown repo>"), data.get("reference_now"), images


def load_policies(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_class(images, policy, now):
    """Return a list of (image, keep, reason) for one class's images."""
    if policy.get("keep_forever", False):
        return apply_keep_forever(images)

    recent_days = policy.get("recent_days", DEFAULT_RECENT_DAYS)
    keep_last_n = policy.get("keep_last_n", DEFAULT_KEEP_LAST_N)
    dangling_days = policy.get("dangling_days", DEFAULT_DANGLING_DAYS)

    decisions = []
    tagged = [img for img in images if not img["untagged"]]
    dangling = [img for img in images if img["untagged"]]

    for image in dangling:
        age = days_since(image["pushed_at"], now)
        keep = age <= dangling_days
        reason = (f"untagged, {age}d old "
                  f"({'<=' if keep else '>'} {dangling_days}d dangling window)")
        decisions.append((image, keep, reason))

    by_branch = defaultdict(list)
    for image in tagged:
        by_branch[image["branch"]].append(image)

    for branch, branch_images in by_branch.items():
        recent, old = partition_recent_and_old(branch_images, now, recent_days)
        for image in recent:
            age = days_since(image["pushed_at"], now)
            decisions.append((image, True,
                               f"{age}d old (<= {recent_days}d recent window)"))

        kept_digests = select_kept_per_branch(old, keep_last_n)
        old_sorted = sorted(old, key=lambda i: i["pushed_at"], reverse=True)
        for image in old_sorted:
            age = days_since(image["pushed_at"], now)
            keep = image["digest"] in kept_digests
            reason = (f"{age}d old, branch '{branch}' "
                       f"({'within' if keep else 'older than'} last "
                       f"{keep_last_n} kept per branch)")
            decisions.append((image, keep, reason))

    return decisions


def build_report(repo, policies, images_by_class, now):
    lines = []
    all_decisions = []

    lines.append(f"Multi-Policy Retention Report for {repo}")
    lines.append("=" * (26 + len(repo)))

    for class_name in sorted(images_by_class):
        policy = policies.get(class_name, {})
        class_images = images_by_class[class_name]
        decisions = evaluate_class(class_images, policy, now)
        all_decisions.extend(decisions)

        kept = sum(1 for _, keep, _ in decisions if keep)
        deleted = len(decisions) - kept
        class_reclaimed = sum(img["size_mb"] for img, keep, _ in decisions if not keep)

        lines.append("")
        lines.append(f"Class: {class_name}  (policy: {json.dumps(policy)})")
        lines.append("-" * (8 + len(class_name)))
        for image, keep, reason in decisions:
            label = image["tag"] if image["tag"] else f"<untagged {image['digest']}>"
            verdict = "KEEP  " if keep else "DELETE"
            lines.append(f"  [{verdict}] {label:<20} {image['size_mb']:>5} MB  {reason}")
        lines.append(f"  Subtotal -- kept: {kept}, deleted: {deleted}, "
                      f"reclaimed: {format_size(class_reclaimed)}")

    total_reclaimed = compute_reclaimed_mb(all_decisions)
    total_kept = sum(1 for _, keep, _ in all_decisions if keep)
    total_deleted = len(all_decisions) - total_kept

    lines.append("")
    lines.append("=" * (26 + len(repo)))
    lines.append(f"TOTAL across all classes -- images: {len(all_decisions)}, "
                 f"keep: {total_kept}, delete: {total_deleted}")
    lines.append(f"TOTAL storage reclaimed if executed: {format_size(total_reclaimed)}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Multi-policy registry retention report")
    parser.add_argument("registry_file", help="Path to a registry_data_multi.json file")
    parser.add_argument("policies_file", help="Path to a policies.json file")
    parser.add_argument("--now", help="ISO timestamp to treat as 'now'")
    args = parser.parse_args()

    repo, reference_now, images = load_registry(args.registry_file)
    policies = load_policies(args.policies_file)

    if args.now:
        now = datetime.fromisoformat(args.now)
    elif reference_now:
        now = datetime.fromisoformat(reference_now)
    else:
        now = datetime.now()

    images_by_class = defaultdict(list)
    for image in images:
        images_by_class[image["image_class"]].append(image)

    print(build_report(repo, policies, images_by_class, now))


if __name__ == "__main__":
    sys.exit(main())
