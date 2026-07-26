"""
Project -- Session 4.4: Packaging Large Model Artifacts

Warm Cache for the Model Artifact Downloader (Pro-path project) -- reference
implementation. See starter.py for the version with check_local_cache() left
as a TODO, and index.html for full instructions.
"""

import argparse
import hashlib
import os
import random
import shutil
import sys
import time

STORAGE_DIR = "storage"
DEST_DIR = "downloaded"
ARTIFACT_NAME = "model-weights-v1.bin"

ARTIFACT_SEED = 42          # the CURRENT, correct model version
STALE_ARTIFACT_SEED = 7     # a DIFFERENT, older model version, for stale_cache
ARTIFACT_SIZE_BYTES = 64 * 1024  # 64 KiB stand-in for a multi-GB real artifact

CHUNK_SIZE = 4096
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 0.2


def _generate_bytes(seed):
    rng = random.Random(seed)
    return bytes(rng.getrandbits(8) for _ in range(ARTIFACT_SIZE_BYTES))


def compute_checksum(path):
    """Compute the SHA-256 checksum of a file, reading it in chunks."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            sha256.update(chunk)
    return sha256.hexdigest()


def ensure_storage_fixtures():
    """Set up `storage/`: the current, correct artifact plus its checksum,
    standing in for object storage or a model registry entry."""
    os.makedirs(STORAGE_DIR, exist_ok=True)
    good_path = os.path.join(STORAGE_DIR, ARTIFACT_NAME)
    if not os.path.exists(good_path):
        with open(good_path, "wb") as f:
            f.write(_generate_bytes(ARTIFACT_SEED))
    return good_path, compute_checksum(good_path)


def seed_local_cache(dest_path, scenario):
    """Set up whatever should already be sitting in DEST_DIR before the
    downloader runs, per scenario -- simulating what a real node/container
    restart would find already on local disk."""
    if os.path.exists(DEST_DIR):
        shutil.rmtree(DEST_DIR)

    if scenario == "cold_start":
        return  # nothing cached -- a brand-new node/container

    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    if scenario == "warm_restart":
        # Exactly the current artifact is already present -- e.g. this
        # container restarted on the same node, and the volume/local disk
        # still has last run's verified download sitting there.
        with open(dest_path, "wb") as f:
            f.write(_generate_bytes(ARTIFACT_SEED))
    elif scenario == "stale_cache":
        # A DIFFERENT (older) model version is present -- e.g. the node
        # last ran an older deployment before this one was rolled out.
        with open(dest_path, "wb") as f:
            f.write(_generate_bytes(STALE_ARTIFACT_SEED))


def simulate_transfer(source_path, dest_path):
    """Simulate a chunked download: copy `source_path` to `dest_path` with
    progress printed, and a tiny artificial delay per chunk -- standing in
    for real, and at real model-artifact sizes, meaningfully slow, transfer
    time."""
    size = os.path.getsize(source_path)
    written = 0
    os.makedirs(os.path.dirname(dest_path) or ".", exist_ok=True)
    with open(source_path, "rb") as src, open(dest_path, "wb") as dst:
        while True:
            chunk = src.read(CHUNK_SIZE)
            if not chunk:
                break
            written += len(chunk)
            dst.write(chunk)
            time.sleep(0.005)
            pct = (written / size) * 100
            print(f"  downloading {ARTIFACT_NAME}: {pct:5.1f}%  ({written}/{size} bytes)", end="\r")
    print()


def check_local_cache(dest_path, expected_checksum):
    """Decide whether the file already at `dest_path` can be trusted as-is,
    with no download at all -- but only ever on a verified checksum match,
    never on presence alone."""
    if not os.path.exists(dest_path):
        return False

    actual_checksum = compute_checksum(dest_path)
    if actual_checksum == expected_checksum:
        print(f"Warm cache HIT: local file already matches expected checksum ({actual_checksum}).")
        print("Skipping download entirely.")
        return True

    print(
        "Local file found, but it's STALE, not corrupted -- checksum doesn't match "
        f"the current artifact (found {actual_checksum}, expected {expected_checksum})."
    )
    print("Discarding it and downloading the current version.")
    os.remove(dest_path)
    return False


def get_artifact(source_path, dest_path, expected_checksum, max_retries=MAX_RETRIES):
    """Get a verified artifact at `dest_path`, using the warm cache when
    possible and falling back to a full verified download otherwise -- the
    same overall shape a real init container would run every time it
    starts."""
    if check_local_cache(dest_path, expected_checksum):
        return True, "cache"

    for attempt in range(1, max_retries + 1):
        print(f"Attempt {attempt}/{max_retries}:")
        simulate_transfer(source_path, dest_path)
        actual_checksum = compute_checksum(dest_path)
        if actual_checksum == expected_checksum:
            print(f"  checksum OK ({actual_checksum})")
            return True, "download"
        print(f"  checksum MISMATCH -- expected {expected_checksum}, got {actual_checksum}. Discarding.")
        os.remove(dest_path)
        if attempt < max_retries:
            time.sleep(RETRY_BACKOFF_SECONDS)

    return False, "download"


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Warm Cache for the Model Artifact Downloader."
    )
    parser.add_argument(
        "--scenario",
        default="cold_start",
        choices=["cold_start", "warm_restart", "stale_cache"],
        help="Which local-cache starting state to simulate (default: cold_start).",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    print(f"=== Warm Cache Model Artifact Downloader (scenario: {args.scenario}) ===\n")

    source_path, expected_checksum = ensure_storage_fixtures()
    dest_path = os.path.join(DEST_DIR, ARTIFACT_NAME)
    seed_local_cache(dest_path, args.scenario)

    print(f"Expected checksum: {expected_checksum}\n")

    start = time.monotonic()
    ok, source = get_artifact(source_path, dest_path, expected_checksum)
    elapsed = time.monotonic() - start

    print()
    if ok:
        print(f"Result: model artifact ready to serve (source: {source}, {elapsed:.2f}s).")
        if source == "cache":
            print("        No transfer time spent at all -- this is the whole point of a warm cache.")
        return 0
    else:
        print("Result: FAILED to obtain a verified artifact. Refusing to start the serving process.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
