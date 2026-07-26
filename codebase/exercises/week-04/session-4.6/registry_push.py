#!/usr/bin/env python3
"""
registry_push.py -- a simulated container registry push + promotion log.

There's no real registry account and no real `docker push` here -- the
point of this script is the *tagging and promotion discipline* from
Session 4.5, not the network call. It:

  1. Computes a stable, content-addressed "digest" for the image build
     context (a stand-in for the real digest a registry would compute),
     so the same source always produces the same digest and a changed
     source always produces a different one.
  2. Refuses to "push" a mutable `latest`-only tag -- every push must
     carry an immutable semantic version, matching Session 4.5's
     tagging convention.
  3. Appends every push and promotion as one JSON line to a local
     registry_log.jsonl "audit trail" -- which is exactly what you'd
     grep through during an incident to answer "what's actually
     running in staging right now, and where did it come from?"
  4. Applies a simple retention rule when listing a service's tags:
     keep the newest N immutable version tags, flag the rest as
     eligible for cleanup -- the same idea Session 4.5 covers for a
     real registry's retention policy.

Usage:
    python registry_push.py push --service inference-svc --version 1.0.0 \
        --env dev --context .

    python registry_push.py promote --service inference-svc --version 1.0.0 \
        --from-env dev --to-env staging

    python registry_push.py list --service inference-svc --keep 3

--------------------------------------------------------------------
ONE function below is left for YOU to implement: compute_digest.
Everything else -- the CLI, the audit log, promotion, retention listing
-- is done for you and calls compute_digest internally. Until it's
implemented, `push` will crash with NotImplementedError.
--------------------------------------------------------------------
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

LOG_FILE = "registry_log.jsonl"
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
VALID_ENVS = ("dev", "staging", "prod")


# ---------------------------------------------------------------------------
# TODO: compute_digest
#
# `context_dir` is a directory (the "build context"). Compute a stable
# sha256-based digest over every tracked file inside it, so that:
#   - the exact same set of files and contents always produces the exact
#     same digest, run after run, machine after machine
#   - changing any file's contents, or adding/removing a file, changes
#     the digest
#
# Steps:
#   1. Walk `context_dir` recursively (os.walk). Skip the directories
#      ".git", "__pycache__", and ".pytest_cache" entirely (don't descend
#      into them) -- mutate `dirs` in place to prune them, the way
#      os.walk expects.
#   2. Skip any file literally named LOG_FILE (registry_log.jsonl) --
#      the log itself shouldn't affect the digest of what's being pushed.
#   3. For every remaining file, in a STABLE, SORTED order (sort the
#      full list of paths before hashing -- os.walk's own order isn't
#      guaranteed to be consistent), feed the hasher:
#        - the file's path RELATIVE to context_dir, with backslashes
#          converted to forward slashes (os.path.relpath, then
#          .replace("\\", "/")), encoded as utf-8
#        - the raw bytes of the file's contents
#   4. Return the digest as the string "sha256:" followed by the first
#      24 hex characters of the hash (hasher.hexdigest()[:24]).
#
# Hint: use hashlib.sha256() once, and call .update(...) repeatedly as
# you walk the sorted file list -- don't create a new hasher per file.
# ---------------------------------------------------------------------------
def compute_digest(context_dir: str) -> str:
    raise NotImplementedError("TODO: implement compute_digest")


def append_log(entry: dict) -> None:
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")


def read_log() -> list[dict]:
    if not os.path.isfile(LOG_FILE):
        return []
    entries = []
    with open(LOG_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def cmd_push(args) -> int:
    if not SEMVER_RE.match(args.version):
        print(f"REJECTED: version '{args.version}' is not a semantic version (expected MAJOR.MINOR.PATCH).")
        print("A registry push must carry an immutable version tag -- 'latest' alone is not enough")
        print("to know what's actually running six weeks from now (Session 4.5's tagging convention).")
        return 1
    if args.env not in VALID_ENVS:
        print(f"REJECTED: env '{args.env}' must be one of {VALID_ENVS}.")
        return 1

    digest = compute_digest(args.context)
    tag = f"{args.service}:{args.version}"
    entry = {
        "action": "push",
        "service": args.service,
        "version": args.version,
        "tag": tag,
        "env_tag": f"{args.service}:{args.env}",
        "digest": digest,
        "env": args.env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    append_log(entry)
    print(f"PUSHED  {tag}  ({args.env})")
    print(f"  digest: {digest}")
    print(f"  moving tag '{args.service}:{args.env}' now points at {args.version}")
    print(f"  recorded in {LOG_FILE}")
    return 0


def cmd_promote(args) -> int:
    entries = [e for e in read_log() if e["action"] == "push" and e["service"] == args.service]
    matching = [e for e in entries if e["version"] == args.version and e["env"] == args.from_env]
    if not matching:
        print(f"REJECTED: no pushed record of {args.service}:{args.version} in env '{args.from_env}'.")
        print("You can only promote a version that was actually pushed and observed in the env")
        print("you're promoting it FROM -- promotion is a pointer move, not a fresh build.")
        return 1

    source = matching[-1]
    entry = {
        "action": "promote",
        "service": args.service,
        "version": args.version,
        "tag": f"{args.service}:{args.version}",
        "env_tag": f"{args.service}:{args.to_env}",
        "digest": source["digest"],
        "env": args.to_env,
        "promoted_from": args.from_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    append_log(entry)
    print(f"PROMOTED {args.service}:{args.version}  {args.from_env} -> {args.to_env}")
    print(f"  digest unchanged: {source['digest']}")
    print("  (the exact same image that was validated in the source env is what moves forward --")
    print("   promotion never rebuilds the image, only repoints a tag)")
    return 0


def cmd_list(args) -> int:
    entries = [e for e in read_log() if e["service"] == args.service]
    if not entries:
        print(f"No history for '{args.service}' -- nothing has been pushed yet.")
        return 0

    versions_seen = []
    for e in entries:
        if e["version"] not in versions_seen:
            versions_seen.append(e["version"])
    # newest first: log is append-only, so reverse chronological == reversed list
    versions_seen.reverse()

    keep = versions_seen[: args.keep]
    prune = versions_seen[args.keep :]

    current_env_tags = {}
    for e in entries:
        current_env_tags[e["env_tag"]] = e["version"]

    print(f"Registry history for '{args.service}' (retention: keep last {args.keep} versions)\n")
    print("Current moving tags:")
    for env_tag, version in sorted(current_env_tags.items()):
        print(f"  {env_tag:<28} -> {version}")

    print("\nImmutable version tags:")
    for v in keep:
        print(f"  KEEP    {args.service}:{v}")
    for v in prune:
        print(f"  PRUNE   {args.service}:{v}   (older than the last {args.keep} versions)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    push = sub.add_parser("push", help="simulate pushing a freshly built image")
    push.add_argument("--service", required=True)
    push.add_argument("--version", required=True, help="semantic version, e.g. 1.0.0")
    push.add_argument("--env", required=True, choices=VALID_ENVS)
    push.add_argument("--context", default=".", help="build context directory to hash (default: .)")
    push.set_defaults(func=cmd_push)

    promote = sub.add_parser("promote", help="simulate promoting an existing image to another env")
    promote.add_argument("--service", required=True)
    promote.add_argument("--version", required=True)
    promote.add_argument("--from-env", required=True, dest="from_env", choices=VALID_ENVS)
    promote.add_argument("--to-env", required=True, dest="to_env", choices=VALID_ENVS)
    promote.set_defaults(func=cmd_promote)

    listing = sub.add_parser("list", help="show tag history and what retention would prune")
    listing.add_argument("--service", required=True)
    listing.add_argument("--keep", type=int, default=3)
    listing.set_defaults(func=cmd_list)

    return parser


def main(argv):
    parser = build_parser()
    args = parser.parse_args(argv[1:])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
