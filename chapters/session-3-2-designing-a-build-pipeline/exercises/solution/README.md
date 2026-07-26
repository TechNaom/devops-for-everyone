# Solution: Add Caching to a Naive Build Pipeline

**Session 3.2 — Designing a Build Pipeline · Core path reference**

This is the corrected version of `build-pipeline.yml`, with a properly
keyed dependency cache added (and a bonus Docker layer cache on the
packaging stage). Your own exact YAML may differ in small ways — what
matters is whether your cache key strategy matches the reasoning below,
not the literal formatting.

## The fix, piece by piece

**1. The cache key is a hash of both lockfiles, not a static string.**

```yaml
key: pip-${{ runner.os }}-${{ hashFiles('requirements.txt', 'requirements-dev.txt') }}
```

`hashFiles()` produces a single hash over the content of both files
together. If neither file changes between two runs, the hash — and
therefore the key — is identical, and the cache correctly restores. If
*either* file changes even slightly (a version bump, a new dependency
added), the hash changes, the key no longer matches anything already
cached, and the pipeline correctly falls through to downloading fresh —
exactly the behavior the naive version's static `deps-cache-v1`-style key
(which never changes at all) would silently fail to produce.

**2. `restore-keys` gives a fallback partial match.**

```yaml
restore-keys: |
  pip-${{ runner.os }}-
```

This is a *prefix* of the real key, missing the hash suffix. If the exact
key misses (because a lockfile changed since the last cache was written),
GitHub Actions falls back to the most recent cache entry whose key starts
with this prefix — i.e., the last cache from this OS, even though it was
built for a slightly different lockfile. `pip install` still resolves and
installs the *actual current* lockfile correctly regardless — the
restore-keys hit just means most of the unchanged packages are already
present locally, so only the genuinely new/changed ones need a real
network fetch. This is a pure speed optimization on top of a still-correct
install step, never a substitute for one.

**3. `pip install` is untouched.**

The naive version's install step and the fixed version's install step are
identical. This is deliberate: the cache never decides what gets
installed — it only decides whether the bytes `pip` needs are already
sitting on local disk or need to come over the network. Correctness always
comes from actually running `pip install -r requirements.txt`, not from
the cache.

**4. Bonus — Docker layer caching on the packaging stage.**

The naive version's `docker build` step rebuilds every layer from
scratch on every run, including the base image pull and the
`pip install -r requirements.txt` layer *inside* the Dockerfile — wasted
work identical in spirit to the dependency-download problem, just one
layer down. The fixed version switches to `docker/build-push-action` with
`cache-from: type=gha` / `cache-to: type=gha,mode=max`, which persists
Docker's build layer cache using GitHub Actions' own cache backend. A
commit that only touches `invoicing_api/` application code (not
`requirements.txt`) reuses the cached base-image and dependency-install
layers and only re-executes the `COPY invoicing_api/` layer onward.

## Why this specific cache key strategy, and not something simpler

A tempting shortcut is keying the cache on something that changes on
*every* run, like the commit SHA (`pip-${{ github.sha }}`) — but that
guarantees a cache miss every single time, since no two different commits
ever share a SHA, which defeats caching entirely. The opposite mistake —
a static key with no reference to the lockfile at all — is the naive bug
this exercise exists to fix: it never invalidates, so it can silently
serve dependency versions that no longer match what the lockfile
specifies. Hashing the lockfile is the one option that changes precisely
when the cached content actually needs to change, and not before and not
after.

## Verifying the fix

If you push this workflow to a real GitHub repository:

1. First run on a fresh repo: cache miss (nothing cached yet), full
   download, and the workflow's cache step reports a new cache saved at
   the end of the run.
2. A second run with no changes to either requirements file: cache hit,
   `pip install` finishes noticeably faster (seconds, not tens of
   seconds), same for `docker build`'s layer cache.
3. A third run that bumps a version in `requirements.txt`: cache key
   changes, exact match misses, `restore-keys` fallback still gives a
   warm start on the packages that didn't change, and the pipeline
   correctly re-resolves and installs the bumped dependency instead of
   silently reusing the old one.
