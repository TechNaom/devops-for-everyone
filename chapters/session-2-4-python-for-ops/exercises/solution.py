#!/usr/bin/env python3
"""
Reference solution -- Session 2.4: Python for Ops

Log-File Scanner (Core-path exercise)

Scans one or more log files, counts lines at or above a given severity
level, and exits non-zero if the total count crosses a threshold -- the
same shape as this chapter's diskcheck.py worked example, applied to log
files instead of disks.

No API key needed, no third-party libraries -- pure Python standard
library.

Run:
    python logscan.py sample_logs/app.log
    python logscan.py sample_logs/app.log sample_logs/db.log --level WARNING --max-errors 3
    python logscan.py sample_logs/app.log --verbose
"""

import argparse
import sys

LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

EXIT_OK = 0
EXIT_THRESHOLD_EXCEEDED = 1
EXIT_FILE_ERROR = 3


def build_parser():
    parser = argparse.ArgumentParser(
        prog="logscan",
        description="Scan one or more log files for lines at or above a "
                     "given severity, and exit non-zero if the total count "
                     "crosses a threshold.",
    )
    parser.add_argument(
        "log_files",
        nargs="+",
        help="One or more log file paths to scan.",
    )
    parser.add_argument(
        "-l", "--level",
        choices=LEVELS,
        default="ERROR",
        help="Minimum severity to count, inclusive (DEBUG/INFO/WARNING/"
             "ERROR/CRITICAL). Default: ERROR.",
    )
    parser.add_argument(
        "-m", "--max-errors",
        type=int,
        default=5,
        help="Total matching-line count at or above which to report "
             "failure. Default: 5.",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print every matching line as it's found, not just the count.",
    )
    return parser


def count_matching_lines(path, min_level, verbose=False):
    min_index = LEVELS.index(min_level)
    matching_levels = LEVELS[min_index:]

    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except FileNotFoundError:
        print(f"ERROR: log file not found: {path}", file=sys.stderr)
        return None
    except PermissionError:
        print(f"ERROR: permission denied reading: {path}", file=sys.stderr)
        return None

    count = 0
    for line in lines:
        if any(level in line for level in matching_levels):
            count += 1
            if verbose:
                print(f"  {path}: {line.rstrip()}")

    return count


def main():
    parser = build_parser()
    args = parser.parse_args()

    total_matches = 0
    any_error = False

    for path in args.log_files:
        count = count_matching_lines(path, args.level, verbose=args.verbose)
        if count is None:
            any_error = True
            continue
        print(f"{path}: {count} line(s) at or above {args.level}")
        total_matches += count

    if any_error:
        sys.exit(EXIT_FILE_ERROR)

    print(f"\nTotal: {total_matches} matching line(s) across {len(args.log_files)} file(s) "
          f"(threshold: {args.max_errors})")

    if total_matches >= args.max_errors:
        print(f"CRITICAL: {total_matches} matches at or above '{args.level}' "
              f"crosses the threshold of {args.max_errors}.")
        sys.exit(EXIT_THRESHOLD_EXCEEDED)

    print("OK: under threshold.")
    sys.exit(EXIT_OK)


if __name__ == "__main__":
    main()
