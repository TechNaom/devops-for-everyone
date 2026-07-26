# Session 3.2 Quiz — Answer Key

Reference: [`weeks/week-03-continuous-integration/session-3.2-designing-a-build-pipeline.md`](../../../weeks/week-03-continuous-integration/session-3.2-designing-a-build-pipeline.md)

---

**1. Answer: B**

Stage order in a build pipeline exists to serve fail-fast: cheapest, most
informative checks first. Lint takes seconds and needs nothing but the
source code; a full test suite can take minutes and needs dependencies
installed and the code built first. Running tests before lint means a
one-character style or type error — something lint would catch in
seconds — now costs the full test suite's runtime to surface, every time
someone makes that class of mistake. (A is false — order is a pipeline
design choice, not a technical constraint; C and D describe mechanisms
unrelated to lint/test ordering.)

---

**2. Model answer**

Nothing about the pipeline itself changes when the lockfile is bumped —
the cache key `deps-cache-v1` is a static string, so it matches (and
restores) the exact same cached dependency directory regardless of what
the lockfile now says. If the install step's behavior allows it to treat
already-present packages in that restored cache as satisfying its
requirements (rather than always fully re-resolving and verifying against
the lockfile), the pipeline can run tests and package an artifact using
the **old, pre-bump dependency version**, while the lockfile on disk says
something different. The build doesn't visibly fail because nothing in
the pipeline's output distinguishes "installed exactly what the lockfile
says" from "found something already present in a stale cache and used
that instead" — the run reports green either way. The gap between what
was actually tested and what the lockfile specifies only surfaces later,
often indirectly, as a behavior or security difference nobody can
immediately trace back to a caching bug.

---

**3. Answer: C — `npm-${{ runner.os }}-${{ hashFiles('package-lock.json') }}`**

This key changes exactly when the thing being cached needs to become
invalid: any change to `package-lock.json` produces a different hash, so
the cache correctly misses and a fresh install occurs. It's also scoped by
OS, since compiled native dependencies can differ across operating
systems. A (`npm-cache`) never changes at all — the classic stale-cache
bug. B (`npm-${{ runner.os }}`) is scoped to OS but still never
invalidates on a real dependency change. D (`npm-${{ github.run_id }}`) is
unique on *every single run*, which means the cache never actually hits —
every run is a guaranteed cache miss, defeating the entire point of
caching.

---

**4. Model answer**

A build artifact is the **versioned, immutable output of one successful
build** — a compiled binary, a container image, a language package (a
wheel, a JAR). Immutability is part of the definition, not an add-on,
because the entire value of an artifact is that once it's built and
tagged, you can reason about it as a fixed, known-good thing: "this exact
artifact passed these exact tests." If an artifact's contents could change
after the fact under the same tag, that guarantee disappears — you'd have
no way to know whether the thing currently deployed under a given tag is
the thing that was actually tested, which undermines the entire reason
for having a distinct "artifact" concept in the first place. If contents
need to change, that's a new build and a new version, never a mutation of
the existing one.

---

**5. Model answer**

It's not impossible because "same commit" doesn't guarantee "same build
output." Two separate builds from identical source can still legitimately
produce different bytes: a dependency version that wasn't fully pinned in
the lockfile resolving slightly differently between the two build runs, a
different build-tool or base-image version present on whichever runner
happened to execute each build, or a floating tag (like an unpinned
`:latest` base image) moving underneath the two builds at different
points in time. Each of those is a way for "what staging tested" and
"what production is running" to quietly diverge, even from one shared git
tag. The pipeline design fix is build-once-deploy-many: build the image
exactly once per commit, tag it immutably (e.g., by git SHA), push it to a
registry, and have both staging and production deploy stages pull that
exact same image by that exact same tag — never trigger an independent
rebuild for each environment.

---

**6. Model answer**

**Benefit:** a shared cache (for example, a shared package-registry proxy
or shared Docker base-layer cache) saves real, aggregate CI time and
compute cost across all 40 teams — a saving that scales with the number
of pipelines using it, since dependency downloads and base-image layers
are largely the same across many services.

**Risk:** a badly-scoped shared cache key can leak across projects that
shouldn't share a cache — two services with different lockfiles both
matching an overly generic key — turning one team's cache-invalidation
mistake into a cross-team incident with a confusing blast radius, and the
shared cache infrastructure itself becomes a new system with its own
uptime and failure modes that the platform team now owns.

**What to cache there:** things that are expensive to reproduce,
deterministic, and where a hash-based key makes staleness both rare and
detectable — dependency downloads keyed on each service's own lockfile
hash, and common Docker base-image layers.

**What to avoid caching there:** anything where a stale hit fails
silently and is expensive to detect — most notably, test results
themselves keyed only on source-file hashes. A skipped test due to a bad
cache hit can pass a pipeline that should have failed, with no failure
signal at all pointing back to the cache as the cause.
