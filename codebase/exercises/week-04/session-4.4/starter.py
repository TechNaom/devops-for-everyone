"""
Exercise -- Session 4.4: Packaging Large Model Artifacts

Model Artifact Downloader (Core-path exercise)

Goal: build the startup-time download pattern from the chapter -- fetch a
model artifact, verify its checksum, and retry a bounded number of times on
a mismatch before failing loudly. This is exactly the init-container /
startup-script pattern a real model-serving container uses to make sure it
never starts serving traffic on top of a corrupted or incomplete download.

No real network calls, no third-party libraries, nothing to sign up for.
"Object storage" is simulated as a local directory (`storage/`), and the
"download" is a chunked local file copy with a deliberate small delay and a
progress print, so it feels like a real transfer without needing one. A
small, deliberately corrupted variant of the artifact stands in for "the
transfer got interrupted / corrupted partway through" -- a common event at
multi-gigabyte scale, simulated here at kilobyte scale so the exercise runs
in well under a second.

Run:
    python starter.py --scenario clean
    python starter.py --scenario flaky
    python starter.py --scenario always_corrupt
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

# Deterministic "model weights" content -- a real artifact would be
# multi-gigabyte binary tensor data; this stand-in is a few KB so the whole
# exercise runs instantly and needs no real infrastructure.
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

            # Simulate corruption partway through the transfer by flipping
            # one byte in this chunk, one time, at roughly the midpoint.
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
    """TODO (this is the exercise): implement the retry-with-checksum-
    verification loop that a real startup script needs.

    Requirements:
      1. Attempt the download up to `max_retries` times.
      2. On each attempt, call `simulate_transfer(...)`, passing
         `corrupt=True` only when `scenario` says this specific attempt
         should be corrupted (see the attempt-numbering hint below).
      3. After each attempt, compute the checksum of `dest_path` with
         `compute_checksum(...)` and compare it to `expected_checksum`.
      4. If it matches: print a success message and return True immediately
         -- don't keep retrying once you have a good file.
      5. If it does NOT match: delete the bad partial/corrupted file at
         `dest_path` (don't leave corrupted bytes lying around!), print a
         clear "checksum mismatch, retrying" message, sleep for
         `RETRY_BACKOFF_SECONDS` (a real system would use a growing
         backoff -- a fixed delay is fine for this exercise), and try again.
      6. If every attempt is exhausted with no match, print a clear failure
         message and return False -- do NOT let a caller treat this as
         success, and do NOT leave a corrupted file behind at `dest_path`.

    How `scenario` should decide whether an attempt is corrupted:
      - "clean":          never corrupt any attempt.
      - "flaky":          corrupt every attempt EXCEPT the last one, so it
                           succeeds just before retries would be exhausted
                           (e.g. with max_retries=3, corrupt attempts 1 and
                           2, let attempt 3 succeed clean).
      - "always_corrupt":  corrupt every single attempt, so retries are
                           exhausted and the function should return False.
    """
    # TODO: implement this whole function.
    raise NotImplementedError("download_with_verification is not implemented yet")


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
