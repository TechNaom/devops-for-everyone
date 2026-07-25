# Exercise — Session 2.4: Python for Ops

## Log-File Scanner

**Goal:** build a real ops CLI tool, the same shape as this chapter's
`diskcheck.py` worked example, but pointed at log files instead of disks.
`starter.py` should scan one or more log files, count lines at or above a
given severity, and exit non-zero if the total count crosses a threshold —
exactly the kind of check a CI job or a monitoring system would run against
fresh application logs.

No API key needed, no third-party libraries — pure Python standard library.

### Instructions

1. Open `starter.py`.
2. Fill in the two TODOs:
   - `build_parser()` — construct the `argparse.ArgumentParser`: a
     positional `log_files` (one or more paths), an optional `-l`/`--level`
     (default `"ERROR"`, restricted via `choices=`), an optional
     `-m`/`--max-errors` (default `5`), and an optional `-v`/`--verbose`
     flag. Every argument needs a `help=` string.
   - `count_matching_lines(path, min_level, verbose=False)` — scan the file
     and count lines at or above `min_level`'s severity, handling
     `FileNotFoundError` and `PermissionError` specifically with clear,
     actionable stderr messages (not a raw traceback).
3. Run it against the provided sample logs:

```bash
python starter.py sample_logs/app.log
python starter.py sample_logs/app.log sample_logs/db.log --level WARNING --max-errors 3
python starter.py sample_logs/app.log --verbose
python starter.py sample_logs/does-not-exist.log
```

### What "done well" looks like

- `python starter.py sample_logs/app.log` (default level `ERROR`, default
  threshold `5`) should report **5** matching lines (4 `ERROR` + 1
  `CRITICAL`, since `CRITICAL` is "at or above" `ERROR`) and exit non-zero
  (`1`), since 5 meets the default threshold of 5 — printing a `CRITICAL:`
  summary line saying so.
- `python starter.py sample_logs/app.log --max-errors 10` should report the
  same 5 matches, but now exit `0` ("OK: under threshold"), since 5 < 10.
- `python starter.py sample_logs/does-not-exist.log` should print a single
  clear line to stderr — `ERROR: log file not found: sample_logs/does-not-exist.log`
  — and exit `3`, **not** crash with a Python traceback.
- `python starter.py --help` should print full usage text generated from
  your `help=` strings, with no extra code required.

### Free/open path

Entirely offline — no API calls, no keys, nothing to sign up for. Pure
standard library (`argparse`, `sys`), runs anywhere Python 3 is installed.

### Optional stretch goal

Try adding a `--count-only` flag that suppresses the per-file breakdown and
prints only the final total-and-verdict line — practice adding one more
`argparse` flag and one more conditional branch to a tool that already
works, which is the shape most real feature requests for an ops CLI take.

## Solution

See `solution.py` in this folder for a complete, runnable reference
implementation (also mirrored at
[`codebase/solutions/week-02/session-2.4/`](../../../codebase/solutions/week-02/session-2.4/)).
