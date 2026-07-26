# Session 3.2: Designing a Build Pipeline

**Week:** 3 — Continuous Integration
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 3.1 made the case that CI's real product isn't "a pipeline" — it's a
fast, trustworthy feedback loop, and every design decision inside that
pipeline should serve fail-fast: put the cheapest, most informative checks
first, so a doomed change dies in thirty seconds instead of thirty minutes.
This chapter takes that principle and turns it into an actual pipeline you
could hand to a team: what stages exist, in what order, what gets cached
between runs, and what "the artifact" a pipeline produces actually is —
because a surprising number of teams get to production without ever
answering that last question precisely, and it costs them later, usually
during an incident, at the worst possible time to be discovering it.

---

## Part 1: The Anatomy of a Build Pipeline

### A pipeline is a sequence of stages, and the sequence is not arbitrary

A build pipeline is nothing more exotic than an ordered list of stages, each
one a gate the change has to pass before the next stage runs. For a typical
service, that list looks like this:

```
checkout -> install dependencies -> lint / static analysis -> build / compile -> test -> package artifact
```

**Checkout** pulls the exact commit under test — obvious, but worth naming,
because "which commit, exactly" is the thing every later stage inherits and
every later artifact gets stamped with. **Install dependencies** resolves
and downloads whatever the code needs to run — packages, libraries, build
tools. **Lint / static analysis** runs fast, purely textual checks: syntax,
style, type-checking, banned-pattern scanning — none of it requires the code
to actually run. **Build / compile** turns source into something
executable — for a compiled language, an actual binary; for an interpreted
one, this stage might just mean "bytecode-compile it" or "bundle it,"
but it still exists as a distinct step because it can fail independently of
both linting and testing. **Test** actually runs the code against
assertions. **Package artifact** takes everything that just succeeded and
produces one immutable, versioned thing — a container image, a compiled
binary, a language-specific package — that later stages of the *delivery*
pipeline (Week 8's territory) will actually deploy.

<!-- what-is: order -->
**What is... the ordering principle behind this sequence?**
Order by cost and information density, cheapest and most informative first
— the exact fail-fast instinct from Session 3.1, applied at the stage
level instead of the test-suite level. Lint takes seconds and needs no
dependencies installed beyond a linter itself; it catches an entire class
of trivial mistakes (a stray import, a type mismatch, an obviously banned
pattern) before you've spent a single second compiling or testing anything.
Compiling is slower than linting but faster than a full test suite, and a
compile failure makes running any tests at all meaningless. Testing is the
most expensive and most informative stage, so it runs last among the
"is this change good" checks — packaging only happens after everything
upstream of it has already said yes, because packaging is expensive
(building a container image, signing it) and pointless to do for code that
was never going to pass anyway.

Get this order backwards — say, running the full test suite before linting
— and a one-character typo costs you the full test suite's runtime to
discover, every single time someone makes that exact class of mistake. At
a handful of runs a day, that's an annoyance. At the hundreds of pipeline
runs a day a mid-sized engineering org generates, that's real, compounding
CI-minutes cost and a materially slower feedback loop for everyone, for a
mistake linting would have caught in seconds.

<!-- code-window -->
```text
pipeline-order-cost.txt

Stage               Typical cost      What it catches
------------------  ----------------  --------------------------------
checkout             ~1-5s             wrong commit, missing branch
install deps         5s (cached) /     missing/broken dependency
                     30-120s (cold)
lint/static analysis  5-20s            style, type errors, banned
                                        patterns -- no execution needed
build/compile        10s-several min   code that doesn't even compile
test                 30s-tens of min   actual behavioral correctness
package artifact      10s-several min  (only reached if everything
                                        above already passed)
```

<!-- real-world: core vs pro -->
**Core-scale vs. org-scale, right from here**
- **Core path:** for a single service with one pipeline, getting the order
  right is a one-time design decision — write the stages in the sequence
  above, and you're most of the way to a sane pipeline.
- **Pro path:** at organization scale, this becomes a *platform* decision.
  If every team hand-writes its own stage ordering, some team eventually
  ships a pipeline that runs its slow integration suite before linting,
  and nobody notices until CI minutes billing becomes a line item someone
  asks about in a budget review. The architect's answer is usually a
  shared, reusable pipeline template (Session 3.5, Pipeline-as-Code, covers
  building these) that encodes the right stage order once, so individual
  teams inherit it instead of re-deriving it — and re-deriving it wrong.

<!-- quick-recap -->
**Quick recap**
- A build pipeline is checkout, install, lint, build, test, package — in
  that order, not an arbitrary one.
- The order exists to fail fast: cheapest, most informative checks first,
  so a doomed change dies as early (and cheaply) as possible.
- At scale, stage ordering becomes a platform-level template decision, not
  something every team re-derives from scratch.

---

## Part 2: Caching — What Actually Gets Cached, and Why Invalidation Is Hard

### Three things a build pipeline actually caches

Caching in a build pipeline almost always targets one of three things:

1. **Dependency downloads** — the packages your `install dependencies`
   stage pulls down. These rarely change between commits (most commits
   don't touch a lockfile at all), so re-downloading them every single run
   is pure waste: the same bytes, over the network, again, for no reason.
2. **Compiled build artifacts** — intermediate compiler output, incremental
   build state, bytecode caches. Recompiling a part of the codebase that
   didn't change is wasted CPU time for an unchanged result.
3. **Docker layer caches** — if packaging means building a container image,
   each `Dockerfile` instruction produces a layer, and unchanged layers
   (installing system packages, installing dependencies) can be reused
   from a previous build instead of rebuilt from scratch.

<!-- what-is: cache key -->
**What is... a cache key, and why does it have to be a hash?**
A cache key is the string a CI system uses to decide "is there already a
cached copy of this thing I can reuse?" For a dependency cache, the
correct key strategy is to **hash the lockfile** (`requirements.txt`,
`package-lock.json`, `poetry.lock`, `go.sum` — whatever pins exact
versions for this language) and use that hash as (or inside) the cache
key: something like `pip-${{ hashFiles('requirements.txt') }}`. The
reasoning: the lockfile's content is *exactly* the thing that determines
whether a previously cached set of downloaded packages is still valid for
this commit. If the lockfile hasn't changed, the hash is identical, and the
cache hits — safely, because "the lockfile is identical" is precisely the
condition under which the previously cached packages are still correct. If
the lockfile changed even slightly — one version bump — the hash changes,
the cache key no longer matches anything, and the pipeline correctly falls
through to a real download.

### Why cache invalidation is the actually hard part

Caching itself is trivial to implement badly: store something after a run,
restore it on the next one. The hard part is making sure a cache is only
reused when it's still *valid*, and the naive way most teams get this wrong
is picking a cache key that's too coarse — one that doesn't actually change
when the thing being cached needs to change.

<!-- real-world: naive cache failure -->
**A concrete, common failure mode**
A pipeline caches its dependency directory under a static key like
`pip-cache` — no lockfile hash, no version pin, just a fixed string. The
first run populates the cache. Every run after that restores it — even
after a teammate bumps a package version in `requirements.txt` to pull in a
security fix. The install step "succeeds" (it finds the packages it needs
already sitting in the restored cache directory and, depending on the exact
install command used, may skip re-resolving them entirely), tests pass
against the **stale, pre-fix dependency version** the cache silently
preserved, and the build ships. Nothing in the pipeline's output says this
happened — the run is green. The gap between "what this pipeline tested"
and "what's actually specified in the lockfile" only surfaces later, if it
surfaces at all, often as a security or behavior difference nobody can
immediately explain, because the CI logs show a clean pass the whole time.

The fix is exactly the hashed-lockfile key from above, paired with one more
detail worth being explicit about: **caching should speed up the install
step, never replace it.** The install command itself (`pip install -r
requirements.txt`, `npm ci`) should still run on every single build; a
cache hit just means that command finds most of what it needs already
downloaded locally instead of pulling it over the network, so it finishes
in seconds instead of minutes. A cache should never be a substitute for
running the real install command — it's an optimization *underneath* it.

Most CI systems (GitHub Actions among them) also support **restore-keys** —
a fallback prefix search when the exact hash misses, so a run with a
slightly changed lockfile can still restore the *closest* previous cache
(most dependencies unchanged, a couple of new ones) and only download the
difference, rather than starting from a completely cold cache. This is
safe precisely because it's a fallback for *speed*, not for *correctness*
— the install command still runs and still resolves against the real,
current lockfile regardless of which cache entry got restored underneath
it.

<!-- quick-recap -->
**Quick recap**
- Cache dependency downloads, compiled build output, and Docker layers —
  the three things that are expensive to produce and usually unchanged
  between runs.
- The correct cache key for a dependency cache is a hash of the lockfile,
  not a static string — the lockfile's content is exactly what determines
  cache validity.
- A stale, coarse cache key is dangerous specifically because it fails
  silently: the build stays green while quietly testing against dependency
  versions that no longer match the lockfile.
- Caching should make the real install command faster, never replace it.

---

## Part 3: Artifact Management — Build Once, Deploy Many Times

### What a build artifact actually is

<!-- what-is: artifact -->
**What is... a build artifact?**
A build artifact is the **versioned, immutable output of a single
successful build** — a compiled binary, a container image, a language
package (a wheel, a JAR, an npm tarball). "Immutable" is load-bearing: once
built and tagged, an artifact's contents never change again. If you need
different contents, you build a *new* artifact with a new version — you
never mutate an existing one in place.

### Build once, deploy many times

The principle that follows directly from artifact immutability: **build the
artifact exactly once per change, then promote that same artifact through
every environment** — dev, staging, production — rather than rebuilding
from source at each stage.

The reasoning is worth being explicit about, because "just rebuild it
again for staging" sounds harmless and usually isn't. Rebuilding
introduces the risk that what you tested is not exactly what you deploy.
A second build, even from the identical source commit, can legitimately
produce different bytes: a floating dependency version resolved slightly
differently between build number one and build number two (if the
lockfile itself was ever loose, or a base image tag moved underneath you),
a different build-tool version on a different runner, or a subtly different
system library present on the machine that happened to run the second
build. Every one of those is a way for "tested" and "deployed" to quietly
stop meaning the same thing — and the failure mode that follows is one of
the hardest to debug in the entire discipline: an incident where staging
was fine and production isn't, and the honest answer to "did we test this
exact artifact" turns out to be no, because "this exact artifact" was never
really a coherent concept in a rebuild-per-stage pipeline.

Build-once-deploy-many closes that gap by construction: the artifact that
passed every test *is*, byte for byte, the artifact that runs in
production, because it's the same file, just promoted, never regenerated.

### Where artifacts get stored

A finished artifact needs somewhere durable, versioned, and access-controlled
to live between "built" and "deployed" — an **artifact registry**. For
container images specifically, that's a container registry (Docker Hub, a
cloud provider's managed registry, or a self-hosted one); Week 4.5,
Container Registries, goes deep on image promotion pipelines and retention
policy specifically, so this chapter only needs to plant the idea: the
registry is the handoff point between "CI built this" and "CD deploys
this," and it's what makes an artifact addressable by a stable,
versioned reference instead of "whatever's currently on this build
server's disk."

<!-- quick-recap -->
**Quick recap**
- A build artifact is a versioned, immutable output — a binary, container
  image, or package — of one successful build.
- Build once, promote many times: rebuilding at each environment risks
  "tested" and "deployed" silently diverging, even from identical source.
- Artifacts live in a registry between build and deploy; Week 4.5 covers
  container registries and promotion pipelines in depth.

---

## Part 4: A Worked Example — Building the Pipeline for `invoicing-api`

Take a concrete small service: `invoicing-api`, a Python FastAPI service
with dependencies pinned in `requirements.txt`, unit and integration tests
under `pytest`, and a final deployable form of a container image. Here's
the actual pipeline, stage by stage:

```
1. checkout            git checkout <commit sha>
2. install deps         pip install -r requirements.txt
                         [cached: keyed on hash(requirements.txt)]
3. lint/static analysis  ruff check . && mypy invoicing_api/
4. test                  pytest --cov=invoicing_api
5. package artifact      docker build -t invoicing-api:<sha> .
                         [cached: Docker layer cache for base image +
                          system/dependency-install layers]
6. publish               push invoicing-api:<git-sha> to the registry
                         tag invoicing-api:<semver> only on a release commit
```

Notice there's no separate "build/compile" stage listed on its own here —
for an interpreted language like Python, that stage effectively collapses
into "install dependencies plus package," which is a real and common
variation on the canonical six-stage list, not a violation of it. A
compiled-language service (Go, Rust, Java) would have a genuine,
independent build stage between install and test.

**What gets cached, concretely:** the pip download cache, keyed on a hash
of `requirements.txt`, so an unchanged dependency set restores in seconds
instead of re-downloading over the network; and the Docker layer cache for
the image's base-OS and dependency-install layers, so a change to
application code alone (not to `requirements.txt`) doesn't force a full
image rebuild from the first `FROM` line down — only the layers that copy
in and touch the changed application code need to actually re-run.

**How the artifact gets versioned and stored:** every successful pipeline
run on every commit produces an image tagged with the immutable git SHA
(`invoicing-api:a3f9c21`) and pushes it to the registry — this is the
*build-once* artifact, produced exactly once, regardless of how many
environments it will eventually run in. A second, human-meaningful tag
(`invoicing-api:v1.4.2`) is applied only on an actual release commit, as a
convenience pointer *at* that same immutable image — not a separate build.
Staging and production deployments (Week 8's territory) pull this exact
image by its SHA-based tag; neither environment ever triggers a rebuild
from source. If a bug turns up in staging, the fix is a new commit, a new
pipeline run, a new SHA-tagged image — never a mutated version of the one
already sitting in the registry.

### The architect-level question: what's actually worth caching?

<!-- real-world: pro path, org-scale caching -->
**Deciding what to cache at organization scale**
Caching is not free — it's a trade-off between the time it saves and the
complexity and staleness-risk it introduces, and that trade-off changes
shape once you're not looking at one pipeline but at dozens of them,
potentially sharing caching infrastructure (a shared GitHub Actions cache
namespace, a shared Nexus/Artifactory instance proxying and caching
upstream package registries, a shared Docker layer-cache backend).

At that scale, an architect has to weigh:
- **Aggregate time saved is real and large.** Shaving even 60-90 seconds
  off a dependency install, multiplied across hundreds of pipeline runs a
  day across dozens of teams, is a genuine, measurable amount of engineer
  waiting-time and CI compute cost saved — not a rounding error.
- **Every cache is a place a staleness bug can hide.** The failure mode
  from Part 2 — a coarse key silently serving stale dependencies — gets
  *worse*, not better, at scale: a badly-scoped shared cache key can leak
  across projects that shouldn't share a cache at all (two services with
  different lockfiles both matching an overly generic key), turning one
  team's cache-invalidation mistake into a cross-team incident with a
  confusing blast radius.
- **Shared caching infrastructure is itself a new system to run.** A
  shared package-proxy cache or shared build-artifact cache becomes a new
  dependency with its own uptime, its own failure modes, and its own
  on-call burden — Flow and Feedback (Session 3.1, Session 1.1) both apply
  to the caching layer itself now, not just to the pipelines using it.

The practical rule that falls out of these trade-offs: cache things that
are **expensive to reproduce, deterministic, and infrequently invalidated**
— dependency downloads and Docker base-image layers are close to ideal
candidates, because a correct hash-based key makes staleness detectable and
rare. Be far more conservative about caching things that are **cheap to
redo, non-deterministic, or where a stale hit is hard to detect** — most
teams should not, for instance, cache test *results* themselves keyed on
source-file hashes alone, because a subtly wrong cache key there means
skipping tests that should have run, and unlike a stale dependency (which
at least still fails loudly if the code truly depends on the new version's
behavior), a skipped test failure mode can be completely silent. The
architect's job isn't "cache everything possible" — it's picking the
specific handful of expensive, safe-to-cache things and instrumenting them
well enough that a cache-invalidation bug gets caught in an hour, not
discovered as a production incident three weeks later.

<!-- quick-recap -->
**Quick recap**
- `invoicing-api`'s pipeline: checkout, install (cached on requirements.txt
  hash), lint, test, package (Docker layer-cached), publish (SHA-tagged,
  immutable) — with a human-meaningful version tag applied only at release,
  pointing at the same image.
- Build once, promote many times: staging and production pull the same
  SHA-tagged image; neither rebuilds from source.
- At org scale, caching decisions are a genuine trade-off (time saved vs.
  staleness risk and new operational surface) — cache what's expensive,
  deterministic, and detectably invalid; be conservative about caching
  what's cheap to redo or where a stale hit fails silently.

---

## Points to Remember

- **Stage order in a build pipeline follows the fail-fast principle**:
  checkout, install, lint/static analysis, build/compile, test, package —
  cheapest and most informative checks first, so a doomed change dies as
  early and cheaply as possible.
- **Caching targets three things**: dependency downloads, compiled build
  output, and Docker layers — all expensive to reproduce and usually
  unchanged between runs.
- **The correct cache key for a dependency cache is a hash of the
  lockfile**, not a static string — this is what makes invalidation
  automatic and safe instead of silent and stale.
- **A build artifact is a versioned, immutable output** of one successful
  build — build it once, then promote that same artifact through every
  environment, because rebuilding risks "tested" and "deployed" quietly
  becoming two different things.
- **Artifacts live in a registry** between build and deploy; Week 4.5
  covers container registries and promotion pipelines specifically.
- **At organization scale, caching is a genuine trade-off**, not a free
  win — cache what's expensive, deterministic, and detectably invalid;
  be conservative where a stale cache hit would fail silently.

---

## Quick Check: Fill in the Blanks

1. Stages in a build pipeline should be ordered cheapest and most
   __________ first, so a doomed change fails as early as possible.
2. The correct cache key for a dependency cache is a __________ of the
   lockfile, not a static string.
3. A build __________ is the versioned, immutable output of one
   successful build — a binary, container image, or package.
4. The principle "build once, __________ many times" means promoting the
   same artifact through every environment instead of rebuilding it at
   each stage.
5. A __________ cache key that never changes is dangerous because a
   pipeline can silently keep serving old dependency versions and still
   report a green build.

**Answers:** 1. informative — 2. hash — 3. artifact — 4. deploy (promote) —
5. static (coarse)

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-03/session-3.2-quiz.md`](../../assessments/quizzes/week-03/session-3.2-quiz.md) · Answer key: [`assessments/answer-keys/week-03/session-3.2-quiz-answers.md`](../../assessments/answer-keys/week-03/session-3.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why does stage order matter in a build pipeline — walk me through why lint runs before test, not after?"*
2. *"Design a cache key strategy for a dependency cache. What's wrong with a static cache key, and how would you fix it?"*
3. *"What's the difference between a build artifact and just 'the output of a build'? Why does immutability matter?"*
4. *"Explain 'build once, deploy many times.' What specifically goes wrong if you rebuild the artifact for every environment instead?"*
5. *"You're advising a platform team supporting 40 pipelines on what's worth caching organization-wide. How do you decide?"*

## Core path — guided activity

**Add caching to a naive pipeline.** You'll take a real GitHub Actions
workflow with checkout, install, lint, test, and package stages — but no
caching at all, so it re-downloads every dependency on every run — and add
a correct dependency cache with a hash-based key and a sensible
restore-keys fallback. Full instructions:
[`codebase/exercises/week-03/session-3.2/`](../../codebase/exercises/week-03/session-3.2/).

## Pro path — extended challenge

Design a build pipeline for a scenario with multiple services sharing a
single monorepo, deciding what should be cached and shared across services
versus scoped per-service, and how artifact versioning should work when
those services have different release cadences.

## What's next

Session 3.3 — **Testing Automation in CI** — goes deep on the test stage
this chapter treated as a single box: unit vs. integration vs. contract
tests, and how to manage flaky tests honestly instead of just retrying
them into silence.
