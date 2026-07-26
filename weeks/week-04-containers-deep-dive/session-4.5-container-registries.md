# Session 4.5: Container Registries

**Week:** 4 — Containers Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 4.1 through 4.4 got you to the point of having a genuinely good
container image: a multi-stage build, a small attack surface, layers ordered
for cache efficiency, and — if you're shipping ML workloads — a sane way to
handle multi-gigabyte model weights without bloating every layer underneath
them. All of that work produces exactly one artifact: an image, sitting on
whatever machine built it.

That image is useless to anyone else until it lives somewhere addressable —
somewhere a staging host, a production cluster, and a teammate's laptop can
all pull the *exact same bytes* from. That "somewhere" is a container
registry, and this chapter is about the three things that turn "we have a
registry" into "we have a registry we can actually trust in production":
how images get named and versioned, how the same image artifact moves
through environments without ever being rebuilt, and how a registry avoids
turning into an ever-growing, unmanageable pile of storage nobody's allowed
to touch.

---

## Part 1: What a Registry Actually Is

### A versioned store, addressed by name

A **container registry** is a storage and distribution system for container
images, organized around one addressing scheme:

```
registry/repository:tag
```

`registry` is the host you're talking to — `docker.io` (Docker Hub),
`ghcr.io` (GitHub Container Registry), `<account>.dkr.ecr.<region>.amazonaws.com`
(Amazon ECR), or a private registry your own organization runs
(Harbor, GitLab's built-in registry, JFrog Artifactory, Google Artifact
Registry, Azure Container Registry). `repository` is the name of the image
within that registry — usually `team/service` or just `service`. `tag` is a
human-assigned label pointing at one specific version of that image.
Underneath the tag, every image is also identified by a **digest** — a SHA256
hash of its content, written as `sha256:...` — which is the one identifier
that's genuinely immutable no matter what happens to tags. A tag is a
pointer; a digest is the thing itself.

<!-- what-is: registry vs repository -->
**What is... the difference between a registry, a repository, and an image?**
A **registry** is the server/service (`ghcr.io`). A **repository** is a
named collection of related images inside that registry
(`ghcr.io/acme/invoice-api`) — usually every version of one service. An
**image** is one specific, immutable set of layers, referenced either by a
tag (`ghcr.io/acme/invoice-api:1.4.2`, which can be *moved* to point at a
different image later) or by digest
(`ghcr.io/acme/invoice-api@sha256:9f86d0...`, which can never point at
anything else). When someone says "pull the image," what they're pulling is
whatever the tag currently resolves to — which is exactly the source of the
mutability problem Part 2 covers in depth.

Pushing and pulling is deliberately simple:

```
docker build -t ghcr.io/acme/invoice-api:1.4.2 .
docker push ghcr.io/acme/invoice-api:1.4.2
docker pull ghcr.io/acme/invoice-api:1.4.2
```

The registry's actual job, underneath that simplicity, is a content-addressed
blob store: layers are stored once, keyed by their own content hash, and
shared across every tag and every repository that happens to include an
identical layer — which is exactly why a base-image layer common to fifty of
your services only takes up storage once, not fifty times.

### Why organizations run private registries at all

Docker Hub and other public registries are free, convenient, and perfectly
fine for open-source projects and personal experiments. Organizations still
stand up their own private registries — Harbor behind their own firewall,
ECR inside their AWS account, GHCR scoped to a private GitHub org — for four
concrete reasons, not just "it feels more secure":

- **Control over what images are actually available.** A private registry
  lets a platform team enforce that only vetted, scanned base images get
  used across the organization, instead of every team independently pulling
  whatever public image looked convenient that week — some of which turn
  out to be unmaintained, or worse, deliberately malicious typosquats of a
  popular image name.
- **Security scanning integration.** Private registries (Harbor, ECR, GAR,
  Artifactory) commonly run vulnerability scanning automatically on every
  push, blocking or flagging images with known CVEs before they're ever
  pullable by a deploy pipeline — a control point that simply doesn't exist
  if images are only ever pulled from the public internet.
- **Avoiding public registry rate limits.** Docker Hub enforces pull-rate
  limits on anonymous and free-tier accounts — a real, well-documented
  problem for CI pipelines and large Kubernetes clusters, where dozens of
  nodes pulling the same public base image simultaneously can get
  rate-limited mid-deploy, turning "our CI is slow today" into "our CI is
  down today." A private registry (or a pull-through cache in front of a
  public one) removes that dependency on someone else's rate limit
  entirely.
- **Keeping proprietary images private, by default.** The actual product —
  your own service's compiled code, baked into an image — usually shouldn't
  be on the public internet at all. A private registry with access control
  tied to your organization's existing identity system (IAM roles, SSO
  groups) is the default place that code lives once it's containerized.

<div class="real-world">
None of this means private registries replace public ones — most
organizations pull public base images (`python:3.12-slim`, `node:20-alpine`)
*through* a private registry's pull-through cache, getting Docker Hub's
convenience plus their own registry's rate-limit insulation and scanning, and
push only their own proprietary images directly.
</div>

---

## Part 2: Image Tagging Strategy — the `latest` Trap

### Why `latest` is convenient and genuinely dangerous

`latest` is Docker's default tag when you don't specify one, and it *feels*
like it means "the newest version" — but it's just a tag like any other,
manually or automatically pointed at whatever image was pushed last. Nothing
in the registry or the Docker tooling enforces that `latest` actually is the
newest, or the most tested, or even a working image at all. That's the whole
problem in one sentence: **`latest` is mutable, and mutability is exactly
what production deployments cannot afford.**

Concretely, walk through what goes wrong. A pipeline builds and pushes
`myapp:latest` on every merge to `main`. Production is deployed by pulling
`myapp:latest`. Six weeks later, an incident happens, and someone asks the
question every postmortem needs answered first: **which build is actually
running in production right now?** With `latest`, there is no answer to that
question from the tag alone. `myapp:latest` today is not the same bytes as
`myapp:latest` a week ago — the tag was silently repointed on every push,
with no record, at the registry level, of what it used to point to. You
can't `docker pull myapp:latest` from six weeks ago to reproduce the bug,
because that specific version no longer has a name. Worse, if two different
hosts pull `myapp:latest` at two different times, straddling a new push,
they can end up running two genuinely different images while believing —
because the tag says so — that they're running the same thing. That's a
concrete, production-grade version of the "wall of confusion" this whole
program keeps coming back to: a deploy pipeline that reports success tells
you nothing if the very identifier it used to deploy doesn't uniquely
identify what got deployed.

<!-- what-is: mutable vs immutable tags -->
**What is... the actual technical distinction between a mutable and an
immutable tag?**
A tag is mutable by default: `docker push` with an existing tag name simply
repoints that tag at the new image's digest, and the registry does not
retain any built-in history of what the tag used to point to. Some
registries (ECR, Harbor, GAR) let you configure **tag immutability** as a
setting — once `myapp:1.4.2` is pushed, the registry will *reject* any
further attempt to push something else under that same tag, forcing a new
tag instead. That server-side enforcement is what actually closes the gap;
just adopting a "we don't overwrite tags" convention without immutability
turned on is a policy, not a guarantee, and policies get violated under
deadline pressure in a way registry-enforced rejection cannot be.

### What a good tagging convention looks like

The fix isn't "never use `latest`" as a slogan — it's tagging every image
that could plausibly be deployed with an identifier that is both **unique**
and **traceable back to the exact code that produced it**. Two identifiers
do that job well, and most mature pipelines use both:

- **A git commit SHA** (or a short SHA, `a3f9c1d`) — the single most
  traceable tag possible, because it points, unambiguously and forever, at
  the exact commit that was built. Given an incident and a running tag, you
  can `git show a3f9c1d` and read the exact diff that's live in production.
- **A semantic version** (`1.4.2`, following `MAJOR.MINOR.PATCH`) — more
  human-meaningful for release notes, changelogs, and communicating "what
  changed" to people who don't think in commit hashes, and it's the natural
  tag to reference from external documentation or a customer-facing
  changelog.

A tagging convention that plays both roles well looks like this: every build
gets tagged with its commit SHA (`myapp:a3f9c1d`) — cheap, automatic, and
always unique — and *release* builds additionally get tagged with a semantic
version (`myapp:1.4.2`) at the point a team decides that specific commit is
a real release. `latest` can still exist, purely as a convenience pointer
for local development or documentation examples (`docker run myapp:latest`
is a fine thing to put in a README) — the rule is simply that **no
production deployment pipeline is ever configured to pull `latest`.**
Production pulls a specific SHA or version tag, full stop, so "what's
running" is always a one-command lookup instead of an educated guess.

<div class="quick-recap">
<span class="label">Quick recap</span>

- A registry is `registry/repository:tag`; a tag is a mutable pointer, a
  digest (`sha256:...`) is the immutable thing itself.
- `latest` is dangerous in production specifically because it's mutable and
  non-reproducible — "deployed from `latest`" doesn't tell you which build
  is actually running.
- Good convention: tag every build with its git commit SHA automatically;
  tag release builds additionally with a semantic version; never point a
  production deploy pipeline at `latest`.
</div>

---

## Part 3: Image Promotion Pipelines

### Build once, promote the same artifact

Session 3.2 established the principle "build once, deploy many times" for
build artifacts in general — the same compiled binary or package should move
through dev, staging, and production unchanged, rather than being rebuilt
fresh at each stage, because rebuilding introduces the exact "same commit,
different bytes" gap that breaks reproducibility. Container registries are
where that principle becomes concrete for images specifically, and it's
called **image promotion**.

The pattern: build the image exactly once, immediately after CI passes,
tagged with its commit SHA. Push it to a registry. Then, as that specific
image clears each stage of testing, **promote** it forward — not by
rebuilding, but by either re-tagging it or copying it into a different
registry namespace that represents the next environment. The image that
runs in production is, byte-for-byte, the same image that was smoke-tested
in staging and the same image that was built the moment CI went green —
never a fresh build compiled against "the same" source a second, third, or
fourth time.

Why does this matter more for images than it might seem to at first? Because
a container build is not guaranteed to be perfectly reproducible even from
identical source: a base image tag can silently point to a new digest
between builds, a package manager can resolve a dependency to a newly
released patch version if it isn't pinned, and build-time timestamps or
cache states can subtly differ. Two builds run minutes apart from the exact
same commit are not guaranteed to produce identical digests. If you rebuild
at every environment stage, you've silently reintroduced the possibility
that staging tested one set of bytes and production is running another —
which defeats the entire point of testing in staging first.

<!-- what-is: promotion mechanics -->
**What is... "re-tagging" or "moving between namespaces," concretely?**
Two common implementations, both of which avoid a rebuild:

1. **Re-tagging within one repository.** The pipeline pulls the SHA-tagged
   image, then pushes it again under a new tag pointing at the identical
   digest — `docker pull myapp:a3f9c1d`, then
   `docker tag myapp:a3f9c1d myapp:staging-verified` and
   `docker push myapp:staging-verified`. No rebuild happens; you're just
   giving an existing set of bytes an additional name.
2. **Copying between registry namespaces or repositories.** Larger
   organizations often use physically separate registries per environment
   (a `dev` registry, a `prod` registry) for access-control reasons —
   promotion means copying the same digest from one to the other
   (`skopeo copy`, or a registry's built-in replication feature), which
   preserves the digest exactly even though the image now lives at a new
   registry address.

Both approaches share the property that matters: the digest never changes.
Whatever `sha256:...` value staging tested is the exact `sha256:...` value
running in production — you can prove it with one command
(`docker inspect --format='{{.Id}}'`), rather than trusting that "the same
commit" means "the same bytes."

### A worked promotion example

Take a small team running one service, `orders-api`, with three
environments: dev, staging, production. Here's the tag and promotion
sequence for a single change, start to finish:

```
1. Developer merges PR #482 to main. Commit SHA: a3f9c1d.

2. CI builds the image once:
     docker build -t registry.acme.dev/orders-api:a3f9c1d .
     docker push registry.acme.dev/orders-api:a3f9c1d

3. CI automatically deploys that exact tag to dev for integration testing.
   No new build -- dev pulls registry.acme.dev/orders-api:a3f9c1d directly.

4. Integration tests pass. The pipeline PROMOTES the same digest by
   re-tagging it, not rebuilding it:
     docker pull registry.acme.dev/orders-api:a3f9c1d
     docker tag  registry.acme.dev/orders-api:a3f9c1d \
                 registry.acme.dev/orders-api:staging
     docker push registry.acme.dev/orders-api:staging

5. Staging runs a load test and a manual QA pass against that image.
   Everything checks out. A release manager decides this is version 2.9.0.

6. On sign-off, the pipeline promotes AGAIN -- still the same digest,
   now with two more tags:
     docker tag registry.acme.dev/orders-api:a3f9c1d \
                registry.acme.dev/orders-api:2.9.0
     docker tag registry.acme.dev/orders-api:a3f9c1d \
                registry.acme.dev/orders-api:production
     docker push registry.acme.dev/orders-api:2.9.0
     docker push registry.acme.dev/orders-api:production

7. Production pulls registry.acme.dev/orders-api:production (or,
   more defensively, pins its deploy manifest directly to
   @sha256:9f86d0... so a later accidental repoint of the "production"
   tag can't silently change what's running).
```

At every stage, `docker inspect --format='{{.Id}}'` on the running container
returns the exact same digest — `a3f9c1d`'s digest, from step 2, all the way
through step 7. Nothing was ever recompiled. The tags `staging`, `2.9.0`, and
`production` are just four different names, at different points in time,
for one single, unchanging set of bytes — which is exactly what lets you
say, with total confidence during an incident, "production is running the
image that passed integration tests on this exact date, built from this
exact commit."

---

## Part 4: Retention Policies

### Why unbounded image storage is a real problem

Every CI run that builds and pushes an image adds another blob to the
registry. Left unmanaged, that's an unbounded, monotonically growing pile:
storage costs scale with total bytes retained, and a registry cluttered with
thousands of stale SHA-tagged images from six-month-old feature branches
makes it materially harder for a human to find the tag that actually
matters right now. Registries need active, deliberate cleanup — a
**retention policy** — the same way log files need rotation and databases
need old-row archival: the underlying resource keeps growing unless
something is actively removing what's no longer needed.

### The real trade-off

Retention policy design is a genuine trade-off, not a "just delete old
stuff" checkbox:

- **Keep too little,** and you lose the ability to roll back to a
  known-good previous version once an incident is already in progress —
  exactly the moment you most need that old image to still exist and be
  pullable. You also lose the ability to reproduce and debug an old bug
  report against the exact image a customer was actually running when they
  hit it.
- **Keep too much,** and storage costs climb indefinitely, and — just as
  importantly as raw cost — the registry becomes cluttered enough that
  finding the tag you actually want among thousands of stale ones becomes
  its own small chore, working against the whole point of a registry being
  a fast, reliable, "look it up in five seconds" system.

The resolution most mature retention policies land on is tiered, based on
how *likely* a given image is to ever be needed again — treating "release"
images and "every commit that happened to pass CI" as fundamentally
different categories, not applying one blanket rule to both.

### A concrete example policy

```
Retention policy for registry.acme.dev/orders-api:

- Tags matching a release pattern (semantic versions: 1.2.3, 2.9.0, etc.)
  -> KEEP INDEFINITELY. These are the tags rollback and audit depend on;
     they're also the fewest in number, so keeping them all costs little.

- All other tags (commit-SHA tags, branch-based tags like feature/foo-a3f9c1d)
  -> KEEP EVERYTHING pushed in the last 30 days, no exceptions. Recent
     history is what active debugging and same-sprint rollback actually
     need.

- After 30 days, for non-release tags:
  -> KEEP only the last 10 tags per branch (most recent by push time).
     Everything older than that, for that branch, is deleted.

- Untagged/dangling image layers (no tag references them at all)
  -> DELETE after 7 days. Nothing can ever be pulled by name if it has
     no tag, so there's no debugging value in keeping these around
     longer than a short buffer for in-flight operations.
```

This policy is deliberately asymmetric: release tags — small in number, high
in value — are kept forever, essentially free in storage terms because
there just aren't that many of them over a service's lifetime. Everything
else — the much larger volume of "every commit that happened to pass CI on
some feature branch" — gets a real expiration, because keeping all of it
forever buys almost nothing (nobody is rolling back to a specific commit
from a feature branch that merged four months ago) while costing real,
compounding storage. Most registries that support retention policies
natively (ECR lifecycle policies, Harbor retention rules, GAR cleanup
policies) let you express something close to this directly as configuration
— rule-based, evaluated automatically, rather than a script someone has to
remember to run.

<div class="quick-recap">
<span class="label">Quick recap</span>

- Unbounded image storage costs money and creates real clutter — registries
  need active retention policies, not indefinite accumulation.
- The trade-off: too little retention loses rollback/debugging ability at
  the worst possible time; too much makes storage costs climb and clutters
  the registry.
- A workable pattern: keep release-pattern tags forever, keep all recent
  (e.g. last-30-days) non-release tags, then cap non-release tags to the
  last N per branch, and clean up untagged/dangling layers quickly.
</div>

---

## Points to Remember

- **A container registry is a versioned storage and distribution system for
  images**, addressed as `registry/repository:tag`; a tag is a mutable
  pointer, while a digest (`sha256:...`) is the immutable identity of the
  actual bytes.
- **Private registries earn their keep** through control over what images
  are available, integrated security scanning, insulation from public
  registry rate limits, and keeping proprietary images off the public
  internet by default.
- **`latest` is mutable and non-reproducible** — production deployments
  should never pull it. A good convention tags every build with its commit
  SHA automatically and tags release builds additionally with a semantic
  version, so "what's running" is always a precise, one-command lookup.
- **Image promotion means building once and moving the same digest forward**
  through dev, staging, and production — via re-tagging or copying between
  registry namespaces — never rebuilding at each stage, which is exactly
  "build once, deploy many times" (Session 3.2) applied specifically to
  container images.
- **Retention policies are a real trade-off**, not a cleanup afterthought: a
  tiered policy — keep release tags forever, keep recent non-release tags,
  cap older non-release tags per branch, clean up dangling layers quickly —
  balances rollback/debugging needs against unbounded storage growth.
- **Core/Pro framing:** knowing how to tag and push an image to a registry
  is Core-path fluency; designing the promotion pipeline and the retention
  policy for a whole organization's fleet of services — where the trade-offs
  are genuinely architectural, not just operational — is the Pro-path
  extension this chapter's project puts into practice.

---

## Quick Check: Fill in the Blanks

1. An image is uniquely and immutably identified by its __________, written
   as `sha256:...`, unlike a tag, which is a mutable pointer.
2. Production deployments should never pull the __________ tag, because it's
   mutable and doesn't tell you which specific build is actually running.
3. The pattern of building an image once and moving the same digest through
   dev, staging, and production by re-tagging or copying it is called image
   __________.
4. A retention policy that keeps tags matching a release pattern
   __________, while capping older non-release tags per branch, balances
   rollback ability against unbounded storage growth.
5. Two common ways to promote an image without rebuilding it are re-tagging
   within one repository, or __________ it between registry namespaces or
   repositories.

**Answers:** 1. digest — 2. latest — 3. promotion — 4. indefinitely (forever) — 5. copying

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-04/session-4.5-quiz.md`](../../assessments/quizzes/week-04/session-4.5-quiz.md) · Answer key: [`assessments/answer-keys/week-04/session-4.5-quiz-answers.md`](../../assessments/answer-keys/week-04/session-4.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why is deploying from a `latest` tag dangerous in production, specifically — walk me through what goes wrong, not just 'it's bad practice.'"*
2. *"Explain image promotion. Why promote the same image through environments instead of rebuilding it at each stage?"*
3. *"Design a tagging convention for a new service from scratch. What gets tagged, when, and by what?"*
4. *"A registry's storage bill triples in six months with no change in traffic. What's your first hypothesis, and how would you confirm it?"*
5. *"Design a retention policy for a registry with both release images and every-commit CI images. What do you keep, what do you delete, and on what timeline?"*

---

## Core path — guided activity

**Retention Policy Checker.** You'll implement a Python script that takes a
list of tagged images (with timestamps and tag names) and a defined
retention policy, and determines exactly which images should be kept versus
deleted — a genuinely runnable simulation of the logic a real registry's
lifecycle policy engine applies. Full instructions:
[`codebase/exercises/week-04/session-4.5/`](../../codebase/exercises/week-04/session-4.5/).

## Pro path — extended challenge

Extend the retention-policy checker to support multiple named policies for
different image classes in the same registry — for example, "release"
images kept forever and "dev" images kept only 14 days — and generate a
human-readable report of exactly what would be deleted and how much storage
would be reclaimed, the kind of report an architect would actually attach to
a change-approval ticket before running a cleanup against a real production
registry.

## What's next

Session 4.6 — **Week 4 Lab: Mini Build Day** — puts every Week 4 session
together: containerize a small inference service with a multi-stage build,
run a security scan against it, and push it through a real registry using
the tagging and promotion conventions this chapter just covered.
