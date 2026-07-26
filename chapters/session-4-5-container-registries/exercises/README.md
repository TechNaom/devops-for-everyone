# Exercise: Retention Policy Checker

**Session:** 4.5 — Container Registries
**Format:** Self-paced, stdlib-only Python — no real registry or network access needed.

## The idea

A real registry retention policy (ECR lifecycle rules, Harbor retention
rules, GAR cleanup policies) is, underneath its UI, just a function: given a
list of tagged images and their push timestamps, decide which ones to keep
and which to delete. This exercise has you build exactly that function
in-memory, against a small simulated "registry" (a JSON file of tagged
images), instead of a real one — so you can run it, test it, and see it
work with nothing installed but Python itself.

The policy you're implementing matches the one described in the chapter:

```
- Tags matching a release pattern (semantic versions like 1.2.3)
    -> KEEP INDEFINITELY

- All other tags, pushed within the last RECENT_DAYS days
    -> KEEP (recent history, no exceptions)

- All other tags, older than RECENT_DAYS, grouped by branch
    -> KEEP only the most recent KEEP_LAST_N per branch; delete the rest

- Untagged images (no tag at all)
    -> KEEP only if pushed within DANGLING_DAYS; delete otherwise
```

## Files

- `registry_data.json` — a simulated registry: a list of image records
  (repo, tag, digest, branch, pushed_at, untagged).
- `retention_checker.py` — the script you'll complete. It parses the JSON,
  applies the policy above, and prints a keep/delete decision (with a
  reason) for every image. Several `TODO` sections are left for you to fill
  in; everything else (data loading, CLI, output formatting) is done for you.
- `solution.py` — the reference implementation, for after you've made a
  genuine attempt.

## Your task

Open `retention_checker.py` and complete the four `TODO` blocks:

1. `is_release_tag(tag)` — return `True` if a tag matches a semantic-version
   release pattern (`MAJOR.MINOR.PATCH`, e.g. `1.4.2`, `2.9.0`), `False`
   otherwise.
2. `days_since(pushed_at, now)` — return how many whole days ago an image
   was pushed, given two `datetime` objects.
3. `decide_non_release_recent(image, now, recent_days)` — return `True`
   (keep) if a non-release image was pushed within `recent_days` of `now`.
4. `select_kept_per_branch(old_images, keep_last_n)` — given a list of
   non-release images for ONE branch, all older than the recent window,
   sorted however you like coming in, return the set of image `digest`s
   that should be kept (the most recent `keep_last_n` by `pushed_at`).

Everything else — grouping by branch, handling untagged images, the report
printer, the CLI entry point — is already wired up to call these four
functions. Once they're implemented correctly, running:

```
python retention_checker.py registry_data.json
```

should print a full keep/delete report for every image in
`registry_data.json`, along with a summary count.

## Checking your work

Compare your implementation and its output against `solution.py` — run it
against the same `registry_data.json` and confirm your output matches line
for line:

```
python solution.py registry_data.json
```

## Verifying it actually runs

```
python -m py_compile retention_checker.py
python retention_checker.py registry_data.json
```

If the first command produces no output, the file is syntactically valid.
The second should print one line per image plus a summary — no stack
traces.
