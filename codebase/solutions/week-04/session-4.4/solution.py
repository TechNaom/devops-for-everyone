"""
Solution -- Session 4.4: Packaging Large Model Artifacts

Model Artifact Downloader (Core-path exercise) -- reference implementation.

See ../../../exercises/week-04/session-4.4/starter.py for the exercise
version with download_with_verification() left as a TODO, and README.md in
that directory for full instructions.

No real network calls, no third-party libraries, nothing to sign up for.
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

ARTIFACT_SEED = 42
ARTIFACT_SIZE_BYTES = 64 * 1024  # 64 KiB stand-in for a multi-GB real artifact

CHUNK_SIZE = 4096
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 0.2  # kept tiny so the exercise stays instant


def _generate_artifact_bytes():
    """Deterministically generate the "model weights" bytes for STORAGE_DIR
    so re-running the script always produces the same source content."""
    rng = random.Random(ARTIFACT_SEED)
    return bytes(rng.getrandbits(8) for _ in range(ARTIFACT_SIZE_BYTES))


def compute_checksum(path):
    """Compute the SHA-256 checksum of a file, reading it in chunks so this
    would scale fine to a real multi-gigabyte file, not just this tiny one."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            sha256.update(chunk)
    return sha256.hexdigest()


def ensure_storage_fixtures():
    """Set up `storage/` the first time this is run: the "good" artifact
    plus its known-good checksum, standing in for what would normally be an
    object-storage bucket or a model registry entry."""
    os.makedirs(STORAGE_DIR, exist_ok=True)
    good_path = os.path.join(STORAGE_DIR, ARTIFACT_NAME)
    if not os.path.exists(good_path):
        with open(good_path, "wb") as f:
            f.write(_generate_artifact_bytes())
    return good_path, compute_checksum(good_path)


def simulate_transfer(source_path, dest_path, corrupt=False):
    """Simulate a chunked download: copy `source_path` to `dest_path` a
    chunk at a time, printing progress, with a tiny artificial delay per
    chunk to mimic real transfer time. If `corrupt` is True, flip a byte
    partway through to simulate a real-world interrupted/corrupted transfer
    -- the failure mode multi-gigabyte downloads hit far more often than
    small ones."""
    size = os.path.getsize(source_path)
    written = 0
    os.makedirs(os.path.dirname(dest_path) or ".", exist_ok=True)

    with open(source_path, "rb") as src, open(dest_path, "wb") as dst:
        while True:
            chunk = src.read(CHUNK_SIZE)
            if not chunk:
                break
            written += len(chunk)

            if corrupt and written >= size // 2 and not getattr(simulate_transfer, "_did_corrupt", False):
                chunk = bytearray(chunk)
                chunk[0] ^= 0xFF  # flip a bit -- guarantees checksum mismatch
                chunk = bytes(chunk)
                simulate_transfer._did_corrupt = True

            dst.write(chunk)
            time.sleep(0.005)  # tiny artificial delay -- feels like a real transfer
            pct = (written / size) * 100
            print(f"  downloading {ARTIFACT_NAME}: {pct:5.1f}%  ({written}/{size} bytes)", end="\r")

    simulate_transfer._did_corrupt = False  # reset for next call
    print()  # move past the \r progress line


def download_with_verification(source_path, dest_path, expected_checksum, scenario, max_retries=MAX_RETRIES):
    """Retry-with-checksum-verification loop -- the startup-time download
    pattern from the chapter: attempt the transfer, verify a checksum
    against a known-good value, retry on mismatch (discarding the bad file
    each time), and fail loudly -- rather than silently proceeding on a
    corrupted artifact -- once retries are exhausted."""
    for attempt in range(1, max_retries + 1):
        is_last_attempt = attempt == max_retries

        if scenario == "clean":
            corrupt_this_attempt = False
        elif scenario == "flaky":
            # Corrupt every attempt except the very last one, so it
            # succeeds just before retries would otherwise be exhausted.
            corrupt_this_attempt = not is_last_attempt
        elif scenario == "always_corrupt":
            corrupt_this_attempt = True
        else:
            corrupt_this_attempt = False

        print(f"Attempt {attempt}/{max_retries}:")
        simulate_transfer(source_path, dest_path, corrupt=corrupt_this_attempt)

        actual_checksum = compute_checksum(dest_path)
        if actual_checksum == expected_checksum:
            print(f"  checksum OK ({actual_checksum})")
            return True

        print(
            f"  checksum MISMATCH -- expected {expected_checksum}, got {actual_checksum}. "
            "Discarding the bad file."
        )
        os.remove(dest_path)

        if not is_last_attempt:
            print(f"  retrying in {RETRY_BACKOFF_SECONDS}s...\n")
            time.sleep(RETRY_BACKOFF_SECONDS)

    print(f"\nExhausted {max_retries} attempts -- never obtained a verified artifact.")
    return False


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Model Artifact Downloader -- simulated startup-time download + checksum verification."
    )
    parser.add_argument(
        "--scenario",
        default="clean",
        choices=["clean", "flaky", "always_corrupt"],
        help="Which simulated transfer scenario to run (default: clean).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=MAX_RETRIES,
        help=f"Maximum download attempts before giving up (default {MAX_RETRIES}).",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    print(f"=== Model Artifact Downloader (scenario: {args.scenario}) ===\n")

    source_path, expected_checksum = ensure_storage_fixtures()
    print(f"Expected checksum (from manifest): {expected_checksum}\n")

    dest_path = os.path.join(DEST_DIR, ARTIFACT_NAME)
    if os.path.exists(DEST_DIR):
        shutil.rmtree(DEST_DIR)

    ok = download_with_verification(
        source_path, dest_path, expected_checksum, args.scenario, args.max_retries
    )

    if ok:
        print("\nResult: model artifact ready to serve.")
        return 0
    else:
        print("\nResult: FAILED to obtain a verified artifact. Refusing to start the serving process.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
