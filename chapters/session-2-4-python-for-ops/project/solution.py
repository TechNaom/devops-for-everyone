#!/usr/bin/env python3
"""
Reference solution -- Session 2.4 Project: Configurable Disk-Usage Checker

Pro-path build: takes this chapter's diskcheck.py and gives it two things a
tool needs before you hand it to a team instead of just running it
yourself:

1. A JSON config file for paths/thresholds, instead of only CLI arguments
   -- so a team can check in a config file per-host or per-environment,
   and CLI flags become overrides for a one-off run, not the only way to
   configure the tool.
2. Real `logging`-module output with a `-v`/`-vv` verbosity flag, instead
   of ad hoc prints -- so an on-call engineer can dial up diagnostic detail
   for one run without redeploying or editing the script.

No third-party libraries -- pure Python standard library.

Usage:
    python solution.py / /var --threshold 50
    python solution.py --config config.json
    python solution.py --config config.json --threshold 95 -v
    python solution.py --config config.json -vv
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
    """Map a -v count to a logging level, writing to stderr (the default
    stream for logging's StreamHandler), keeping diagnostics separate from
    the CRITICAL/OK result lines this tool prints to stdout."""
    if verbosity >= 2:
        level = logging.DEBUG
    elif verbosity == 1:
        level = logging.INFO
    else:
        level = logging.WARNING

    logging.basicConfig(
        level=level,
        format="%(levelname)s [%(name)s] %(message)s",
        stream=sys.stderr,
    )


def load_config(path):
    """Load a JSON config file. Returns a dict on success, or None on a
    handled error (already logged)."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            config = json.load(handle)
    except FileNotFoundError:
        log.error("config file not found: %s", path)
        return None
    except PermissionError:
        log.error("permission denied reading config file: %s", path)
        return None
    except json.JSONDecodeError as exc:
        log.error("config file is not valid JSON (%s): %s", path, exc)
        return None

    if not isinstance(config, dict):
        log.error("config file must contain a JSON object, got: %s", type(config).__name__)
        return None

    log.debug("loaded config from %s: %r", path, config)
    return config


def resolve_settings(args, config):
    """Merge CLI args and a (possibly None) config dict into final
    (paths, threshold) settings. CLI values always win when both are given.

    Returns (paths, threshold) on success, or (None, None) if no paths were
    supplied by either source (a genuine usage error).
    """
    config = config or {}

    paths = args.paths if args.paths else config.get("paths", [])
    threshold = args.threshold
    if threshold is None:
        threshold = config.get("threshold", DEFAULT_THRESHOLD)

    if not paths:
        return None, None

    return paths, float(threshold)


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
