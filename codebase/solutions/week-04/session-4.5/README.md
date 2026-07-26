# Solution: Retention Policy Checker

Reference implementation for [`codebase/exercises/week-04/session-4.5/`](../../../exercises/week-04/session-4.5/).

## Run it

```
python retention_checker.py registry_data.json
```

`registry_data.json` embeds a `reference_now` timestamp
(`2026-07-26T00:00:00`) so the report is fully deterministic without passing
`--now` explicitly; pass `--now <ISO timestamp>` to evaluate the same data
against a different point in time.

## What the four completed functions do

- `is_release_tag(tag)` — regex-matches `MAJOR.MINOR.PATCH` semantic
  versions (`RELEASE_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")`); `None`
  (untagged images) is never a release tag.
- `days_since(pushed_at, now)` — `(now - pushed_at).days`, the whole-day
  difference between two `datetime` objects.
- `decide_non_release_recent(image, now, recent_days)` — `True` if
  `days_since(...) <= recent_days`.
- `select_kept_per_branch(old_images, keep_last_n)` — sorts the branch's
  older images newest-first by `pushed_at` and returns the digests of the
  first `keep_last_n` as a set.

## Expected output against the sample data

With `RECENT_DAYS=30`, `KEEP_LAST_N=3`, `DANGLING_DAYS=7` against
`registry_data.json`:

- Both release tags (`2.9.0`, `2.8.0`) — **KEEP** (indefinitely).
- The two most recent `main`-branch commit tags (~1 and ~4 days old) —
  **KEEP** (within the 30-day recent window).
- Of the eight older `main`-branch commit tags (~44–79 days old), the three
  most recent (~44d, ~49d, ~54d) — **KEEP**; the remaining five (~59d,
  ~64d, ~69d, ~74d, ~79d) — **DELETE** (older than the last 3 kept per
  branch).
- Both `feature/login`-branch commit tags (~99d, ~109d) — **KEEP** (only 2
  images on that branch, under the `keep_last_n=3` cap).
- The untagged image ~2 days old — **KEEP** (within the 7-day dangling
  window); the untagged image ~19 days old — **DELETE**.

Totals: 16 images, 10 kept, 6 deleted.

## Verified

```
python -m py_compile retention_checker.py   # no output = syntactically valid
python retention_checker.py registry_data.json   # prints full report, no traceback
```
