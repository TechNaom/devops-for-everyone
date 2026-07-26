# Exercise: Add Caching to a Naive Build Pipeline

**Session 3.2 — Designing a Build Pipeline · Core path**

`build-pipeline.yml` is a real GitHub Actions workflow for `invoicing-api`,
a small Python/FastAPI service, with the full stage sequence from the
lesson: checkout, install dependencies, lint, test, package. Every stage
works. But there is **no caching anywhere** — every single run re-downloads
every dependency from scratch, even on a commit that didn't touch
`requirements.txt` or `requirements-dev.txt` at all.

**Requirements:** none to actually execute this locally — this is a
read-and-edit exercise against the workflow file itself. If you have a
GitHub repo available, you're welcome to push this workflow and watch it
run for real; the `pip install` step timing is the easiest way to feel the
difference caching makes.

**Time:** ~20–25 minutes.

---

## The task

Open `build-pipeline.yml` and look specifically at the **Install
dependencies** step. There is no `actions/cache` step anywhere in this
file — every run starts from zero and downloads `fastapi`, `uvicorn`,
`pydantic`, `pytest`, `ruff`, and `mypy` fresh from PyPI, every time,
regardless of whether anything actually changed.

### Task 1 — Estimate the cost

For a team running this pipeline on every push and every PR update (a
realistic 30–50 times a day for an active service), roughly estimate how
much cumulative time is spent re-downloading identical dependencies that
haven't changed since the last run. There's no exact "correct" number
here — the point is to notice that "it's only 30-60 seconds" adds up fast
once you multiply by real-world run frequency.

### Task 2 — Identify what's cacheable, and what isn't

Look at the five stages in the file. Which stage(s) produce something
worth caching between runs? Which stages (lint, test, package) shouldn't
have their actual *results* cached, even though caching applies to the
pipeline as a whole? (Hint: re-read Part 2 of the lesson on why caching
test results themselves is dangerous, even though caching *dependencies*
used to run those tests is exactly the right move.)

---

## Debug the Reasoning

Add a dependency cache step to `build-pipeline.yml`, immediately before
the **Install dependencies** step. Your cache step must:

1. **Use a hash-based cache key**, not a static string — key it on a hash
   of both lockfiles (`requirements.txt` and `requirements-dev.txt`), since
   either one changing means the installed dependency set needs to change.
2. **Include a `restore-keys` fallback** that can still restore a
   *partial* match (same OS, different lockfile hash) so a lockfile change
   still gets a warm start on the packages that didn't change, instead of
   a fully cold cache.
3. **Never replace the actual `pip install` command.** The install step
   must still run on every single build, cache hit or not — the cache only
   needs to make that command finish faster, not skip it.

A working cache step looks roughly like this shape (you'll need to fill in
the specifics):

```yaml
- name: Cache pip dependencies
  uses: actions/cache@v4
  with:
    path: ~/.cache/pip
    key: ???-${{ runner.os }}-${{ hashFiles('???', '???') }}
    restore-keys: |
      ???-${{ runner.os }}-
```

---

## Checking your work

There's no automated grader for this one — compare your edited
`build-pipeline.yml` against
[`codebase/solutions/week-03/session-3.2/build-pipeline.yml`](../../../solutions/week-03/session-3.2/build-pipeline.yml),
which includes the full corrected workflow plus a written explanation of
each caching decision. Confirm specifically that:

- Your cache `key` includes `hashFiles(...)` over both requirements files
  (not a static string, and not just `runner.os` alone).
- Your `restore-keys` entry is a strict *prefix* of your `key` (so a
  partial match is still possible on a lockfile change).
- The `pip install` command itself is untouched — still runs every time,
  cache hit or miss.
