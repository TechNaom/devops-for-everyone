#!/usr/bin/env python3
"""
Session 2.4 Project: Configurable Disk-Usage Checker (Pro-path)

Take this chapter's diskcheck.py and give it two things a tool needs before
you hand it to a team instead of just running it yourself:

1. A JSON config file for paths/thresholds, instead of only CLI arguments
   -- so a team can check in a config file per-host or per-environment, and
   CLI flags become overrides for a one-off run, not the only way to
   configure the tool.
2. Real `logging`-module output with a `-v`/`-vv` verbosity flag, instead
   of ad hoc prints -- so an on-call engineer can dial up diagnostic detail
   for one run without redeploying or editing the script.

No third-party libraries -- pure Python standard library.

Usage once complete:
    python starter.py / /var --threshold 50
    python starter.py --config config.json
    python starter.py --config config.json --threshold 95 -v
    python starter.py --config config.json -vv
"""

import argparse
import json
import logging
import shutil
import sys

EXIT_OK = 0
EXIT_THRESHOLD_EXCEEDED = 1
EXIT_CONFIG_ERROR = 2
EXIT_PATH_ERROR = 3

DEFAULT_THRESHOLD = 90.0

log = logging.getLogger("diskcheck")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="diskcheck",
        description="Check disk usage across one or more paths, configured "
                     "via CLI arguments and/or a JSON config file.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Paths to check. Optional if --config supplies paths; any "
             "paths given here are used INSTEAD of the config file's paths.",
    )
    parser.add_argument(
        "-c", "--config",
        help="Path to a JSON config file with 'paths' and/or 'threshold' "
             "keys. CLI arguments always take priority over config values.",
    )
    parser.add_argument(
        "-t", "--threshold",
        type=float,
        default=None,
        help="Usage percent to flag at. Overrides the config file's "
             "threshold if both are given. Falls back to 90.0 if neither "
             "is given.",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="count",
        default=0,
        help="Increase diagnostic detail. -v shows per-path INFO messages; "
             "-vv shows DEBUG detail too. Default: only warnings/errors.",
    )
    return parser


def configure_logging(verbosity):
    """TODO: configure the root logger's level based on `verbosity` (the
    -v count from argparse's action="count"):

      verbosity == 0  -> logging.WARNING (the default -- quiet)
      verbosity == 1  -> logging.INFO    (-v)
      verbosity >= 2  -> logging.DEBUG   (-vv or more)

    Use logging.basicConfig(level=..., format=..., stream=sys.stderr) --
    diagnostics belong on stderr, same principle as Part 3 of the lesson.
    A format like "%(levelname)s [%(name)s] %(message)s" is a reasonable
    choice.
    """
    # TODO: implement this
    pass


def load_config(path):
    """TODO: load a JSON config file at `path` and return it as a dict.

    Handle these errors specifically, logging a clear message via
    log.error(...) and returning None for each (do not let any of them
    crash the script):
      - FileNotFoundError -- the config file doesn't exist
      - PermissionError -- the config file exists but can't be read
      - json.JSONDecodeError -- the file exists and is readable, but isn't
        valid JSON

    Also check that the parsed result is a dict (a JSON config should be an
    object, e.g. {"paths": [...], "threshold": 50} -- not a bare list or a
    number) -- log an error and return None if it isn't.

    On success, return the parsed dict.
    """
    # TODO: implement this
    return None


def resolve_settings(args, config):
    """TODO: merge CLI args and a (possibly None) config dict into final
    (paths, threshold) settings.

    Rules:
      - If args.paths is non-empty, use it. Otherwise fall back to
        config.get("paths", []) (treat a missing/None config as {}).
      - If args.threshold is not None, use it. Otherwise fall back to
        config.get("threshold", DEFAULT_THRESHOLD).
      - If there are still no paths after both fallbacks, return
        (None, None) -- the caller treats that as a usage error.

    Return (paths, threshold) as a tuple, with threshold coerced to float.
    """
    # TODO: implement this
    return None, None


def check_path(path, threshold):
    log.debug("checking path: %s", path)
    try:
        usage = shutil.disk_usage(path)
    except FileNotFoundError:
        print(f"ERROR: path does not exist: {path}", file=sys.stderr)
        return None
    except PermissionError:
        print(f"ERROR: permission denied reading: {path}", file=sys.stderr)
        return None

    percent_used = (usage.used / usage.total) * 100
    log.info("%s: %.1f%% used", path, percent_used)
    return percent_used, percent_used >= threshold


def main():
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(args.verbose)

    config = None
    if args.config:
        config = load_config(args.config)
        if config is None:
            sys.exit(EXIT_CONFIG_ERROR)

    paths, threshold = resolve_settings(args, config)
    if paths is None:
        parser.error("no paths given -- pass paths as arguments, or supply "
                      "them via --config's 'paths' list.")

    log.debug("resolved settings: paths=%s threshold=%s", paths, threshold)

    any_error = False
    any_over = False

    for path in paths:
        result = check_path(path, threshold)
        if result is None:
            any_error = True
            continue

        percent_used, is_over = result
        if is_over:
            any_over = True
            print(f"CRITICAL: {path} is {percent_used:.1f}% full "
                  f"(threshold: {threshold}%)")
        else:
            print(f"OK: {path} is {percent_used:.1f}% full")

    if any_error:
        sys.exit(EXIT_PATH_ERROR)
    if any_over:
        sys.exit(EXIT_THRESHOLD_EXCEEDED)
    print(f"OK: all {len(paths)} path(s) under {threshold}% threshold.")
    sys.exit(EXIT_OK)


if __name__ == "__main__":
    main()
