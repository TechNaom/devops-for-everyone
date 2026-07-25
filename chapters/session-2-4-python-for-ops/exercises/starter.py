#!/usr/bin/env python3
"""
Exercise -- Session 2.4: Python for Ops

Log-File Scanner (Core-path exercise)

Goal: build a real ops CLI tool, the same shape as this chapter's
diskcheck.py, but for log files instead of disks. Given one or more log
file paths, scan each for lines at or above a given severity level, count
them, and exit non-zero if the total count crosses a threshold.

No API key needed, no third-party libraries -- pure Python standard
library. Sample log files are provided in the sample_logs/ directory next
to this file.

Run:
    python logscan.py sample_logs/app.log
    python logscan.py sample_logs/*.log --level ERROR --max-errors 3
    python logscan.py sample_logs/app.log --verbose
"""

import argparse
import sys

# Severity levels this tool understands, in increasing order of severity.
# A --level of "ERROR" should match ERROR and CRITICAL lines, but not
# WARNING or INFO -- i.e. "at or above" the requested level.
LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

EXIT_OK = 0
EXIT_THRESHOLD_EXCEEDED = 1
EXIT_FILE_ERROR = 3


def build_parser():
    """TODO: build and return an argparse.ArgumentParser for this tool.

    Requirements:
      - A positional argument `log_files`, accepting one or more paths
        (nargs="+").
      - An optional `-l`/`--level` argument, default "ERROR", restricted to
        one of the values in LEVELS (hint: argparse's `choices=` parameter
        does this validation for you -- look it up).
      - An optional `-m`/`--max-errors` argument, type int, default 5 --
        the count of matching lines at or above which the tool should
        report failure.
      - An optional `-v`/`--verbose` flag (action="store_true") that, when
        set, prints every matching line as it's found, not just the final
        count.
      - A `description=` for the parser and a `help=` string for every
        argument -- this is what makes `--help` actually useful.
    """
    # TODO: implement this
    return None


def count_matching_lines(path, min_level, verbose=False):
    """TODO: scan the file at `path` and return the number of lines whose
    severity is at or above `min_level`.

    A line "matches" if it contains one of the level names in LEVELS at or
    above `min_level`'s position in that list, as a whole word (a simple
    substring check like `"ERROR" in line` is good enough for this
    exercise -- you don't need real log-format parsing).

    If `verbose` is True, print each matching line as you find it.

    Handle these errors specifically (do not let them crash the script):
      - FileNotFoundError: the path doesn't exist. Print
        "ERROR: log file not found: <path>" to stderr and return None.
      - PermissionError: the path exists but can't be read. Print
        "ERROR: permission denied reading: <path>" to stderr and return
        None.

    Hint: LEVELS.index(min_level) gives you the minimum severity's
    position; a matching line is one containing any level name whose
    index is >= that position.
    """
    # TODO: implement this
    return None


def main():
    parser = build_parser()
    if parser is None:
        print("build_parser() isn't implemented yet.", file=sys.stderr)
        print("Fill in the TODOs in logscan.py, then run this again.", file=sys.stderr)
        sys.exit(EXIT_FILE_ERROR)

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
