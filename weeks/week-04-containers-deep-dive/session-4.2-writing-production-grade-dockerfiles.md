# Session 4.2: Writing Production-Grade Dockerfiles

**Week:** 4 — Containers Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 4.1 covered *why* containers exist — the isolation problem namespaces and cgroups solve. This chapter is about the artifact that actually defines a container image: the Dockerfile. Almost anyone can write a Dockerfile that builds and runs. Far fewer write one that's actually fit for production — small, fast to pull, cheap to rebuild, and free of tools an attacker could use if they ever got a shell inside it.

The gap between "it builds" and "it's production-grade" comes down to three disciplines: choosing the right base image, ordering instructions so Docker's build cache actually helps you instead of working against you, and using multi-stage builds so your compilers, dev dependencies, and build tools never make it into the image that actually runs in production. This chapter covers all three, with a full worked before/after example you can hold up against any Dockerfile you write from here on.

---

## Part 1: Dockerfile Fundamentals Done Right

### Base image selection: smaller isn't just about disk space

Every Dockerfile starts with `FROM <some-image>`, and that one line decides more about your final image's size and attack surface than almost anything else in the file. A full `node:20` or `python:3.12` image is built on Debian and ships a general-purpose Linux userland — a shell, package manager, compilers in some variants, and a long tail of libraries your application will never touch. That's convenient for local development, and it's exactly what you don't want shipping to production: every package in that image is something that could theoretically contain a vulnerability, and none of it does your application any good once it's running.

Two common ways to shrink that surface:

- **`-slim` variants** (e.g. `node:20-slim`, `python:3.12-slim`) are still Debian-based and still use **glibc**, but strip out documentation, most compilers, and anything not needed to run (not build) an application. You get most of the size reduction with none of the compatibility risk described below.
- **`alpine`-based images** (e.g. `node:20-alpine`, `python:3.12-alpine`) are built on Alpine Linux, which uses **musl libc** instead of **glibc** and BusyBox instead of GNU coreutils. Alpine images are dramatically smaller (often 5–10x smaller than the Debian equivalent) precisely because musl and BusyBox are minimal by design.

The honest gotcha with Alpine: musl is not glibc, and it isn't always a drop-in replacement. Precompiled binary wheels and native Node addons are frequently built against glibc; on Alpine they either fail to install, fail at import/require time with a missing-symbol error, or silently behave differently under edge-case locale or DNS-resolution behavior (musl's `getaddrinfo` implementation has historically differed from glibc's in ways that have caused real, hard-to-diagnose production bugs). The practical rule: reach for Alpine when your dependency tree is known to be musl-clean (pure JavaScript, statically linked Go binaries, packages you've verified build cleanly against musl) and reach for a `-slim` variant when you have native dependencies with any doubt about compatibility. "Alpine is always better because it's smaller" is a real, common mistake — smaller only matters if it also builds and runs correctly.

### Instruction ordering: making the build cache work for you, not against you

Docker builds an image as a stack of layers, one per instruction, and caches each layer. On a rebuild, Docker walks the Dockerfile from the top, and as long as an instruction and its inputs are unchanged, it reuses the cached layer instead of re-executing it — **but the moment one instruction's cache is invalidated, every instruction after it is rebuilt from scratch**, even if their own inputs didn't change.

That single rule is the entire reason instruction order matters. Consider the most common mistake in real Dockerfiles:

```dockerfile
FROM node:20-slim
WORKDIR /app
COPY . .
RUN npm ci
CMD ["node", "index.js"]
```

`COPY . .` copies the *entire* application, including source files that change on every commit. Docker fingerprints a `COPY` layer by hashing the files being copied — so this layer's cache is invalidated on every single code change, which then invalidates `RUN npm ci` right after it, forcing a full dependency reinstall on every build, even when `package.json` didn't change at all.

The fix is to copy only what a given instruction actually needs, ordered from **least frequently changed to most frequently changed**:

```dockerfile
FROM node:20-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
CMD ["node", "index.js"]
```

Now `package.json`/`package-lock.json` — which change rarely, only when a dependency is actually added or bumped — are copied first, and `npm ci` only re-runs when those specific files change. Application source code, which changes on nearly every commit, is copied last, so a normal code change busts only the final `COPY . .` layer, and the (often much slower) dependency-install step stays cached. The same principle applies to any package manager: `pip install -r requirements.txt` before `COPY . .` in Python, `go mod download` before copying `.go` source files in Go.

**What is... a build context, and why does it matter here?**
The **build context** is the set of files sent to the Docker daemon when a build starts — normally the entire directory you run `docker build` from. Every `COPY`/`ADD` instruction pulls from that context, not your whole filesystem, which is exactly why an overlooked `node_modules/` or `.git/` directory sitting in the build context can silently balloon build time and image size even before you decide what to actually put in the image. A `.dockerignore` file (Part 3) is the fix.

---

## Part 2: Multi-Stage Builds

### The mechanism

A Dockerfile isn't limited to one `FROM` line. **Multi-stage builds** let you write several `FROM` statements in a single Dockerfile, each starting a fresh, independent build stage:

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine
WORKDIR /app
COPY --from=builder /app/dist ./dist
```

Each `FROM` resets the filesystem to that stage's base image — the second stage does *not* inherit anything from the first automatically. The only way artifacts cross from one stage into another is `COPY --from=<stage-name-or-index>`, which pulls specific files out of an earlier, already-built stage into the current one. Stages can be named (`AS builder`) and referenced by name, or referenced by their zero-based index (`COPY --from=0 ...`) if unnamed.

### The actual problem this solves

A build stage routinely needs things a running application never does: a compiler toolchain, `devDependencies` (test frameworks, type checkers, bundlers), build caches, and sometimes an entire second language runtime just to run a build script. None of that belongs in the image that actually serves traffic — every one of those tools is both dead weight (bytes nobody needs at runtime) and attack surface (a compiler or package manager inside a compromised container is a gift to whoever compromised it, giving them tools to build and run arbitrary code on the box they just broke into).

Multi-stage builds let the **builder stage** carry all of that weight freely — install `devDependencies`, run `tsc` or `webpack` or a Go compiler, do whatever the build genuinely requires — while the **final stage** starts from a clean, minimal base and pulls across only the compiled output: a `dist/` folder, a single static binary, a wheel file. The builder stage, and everything installed inside it, is discarded entirely once the build finishes; only what you explicitly `COPY --from` survives into the image that gets pushed to a registry and deployed.

**What is... the difference between COPY --from a build stage and COPY --from an external image?**
`COPY --from=builder` pulls from a stage defined earlier in *this* Dockerfile. Docker also supports `COPY --from=<image-name>`, pulling files directly from any other image (local or registry), without that image needing to be a stage in your build at all — a common pattern for pulling a static tool (e.g. `grpc_health_probe`, `dumb-init`) straight from its own published image rather than building it yourself.

---

## Part 3: Image-Size Discipline

Smaller images matter for reasons beyond "less disk space used." A smaller image pulls faster — in CI/CD, where every pipeline run pulls a fresh image, and at deploy time, where a slow pull directly delays how fast a new version reaches users or how fast an autoscaler can bring up a new replica under load. A smaller image also has a **smaller attack surface** — fewer packages installed means fewer possible CVEs to track and patch, and no compiler or package manager available to an attacker who does get a shell. In some orchestration contexts (serverless container platforms, aggressive autoscalers), image size also has a direct, measurable effect on cold-start latency, since the runtime has to fetch and unpack the image before a container can even begin executing.

Four concrete techniques, in the order they usually give the most benefit for the least effort:

1. **Multi-stage builds** (Part 2) — the single biggest lever, since it removes entire categories of tooling (compilers, `devDependencies`) from the final image rather than trimming around the edges of them.
2. **Minimal base images** (Part 1) — a `-slim` or Alpine base instead of a full distribution, chosen with the glibc/musl compatibility question already answered.
3. **`.dockerignore`** — a file, syntactically identical to `.gitignore`, that excludes files from the build context entirely before the first `COPY` even runs:
   ```
   node_modules
   .git
   *.log
   Dockerfile
   .dockerignore
   npm-debug.log
   ```
   Without it, a stray `node_modules/` (which should be reinstalled inside the container, not copied in from the host) can add hundreds of megabytes to the build context and, if a careless `COPY . .` picks it up, to the image itself.
4. **Combining `RUN` commands**, *where it genuinely helps* — each `RUN` creates a new layer, and package-manager cache files written in one `RUN` still occupy space in that layer even if a later `RUN` deletes them, because earlier layers are immutable once written:
   ```dockerfile
   # Two RUNs: the apt cache from the first RUN is baked into a layer
   # that the second RUN's rm -rf cannot shrink.
   RUN apt-get update && apt-get install -y curl
   RUN rm -rf /var/lib/apt/lists/*

   # One RUN: install and cleanup happen inside the same layer.
   RUN apt-get update && apt-get install -y curl \
       && rm -rf /var/lib/apt/lists/*
   ```
   This is a real, measurable saving for package-manager cache cleanup specifically — but it's not a rule to apply everywhere. Combining unrelated `RUN` steps that don't share a cleanup dependency mostly just costs you cache granularity (a change to one step now busts the whole combined layer) for no real size benefit. Reach for this technique specifically where an install-then-cleanup pattern is involved, not as a blanket "fewer layers is always better" rule.

---

## Part 4: A Worked Before/After Example

Take a small Node.js/TypeScript HTTP service: a `package.json` with `express` as a runtime dependency and `typescript`/`@types/node` as dev dependencies, and a build script (`tsc`) that compiles `src/index.ts` into `dist/index.js`.

**Before — naive, single-stage:**

```dockerfile
FROM node:20
WORKDIR /app
COPY . .
RUN npm install
RUN npm install -g typescript
RUN npm run build
EXPOSE 3000
CMD ["node", "dist/index.js"]
```

Walking through what's actually wrong here: `FROM node:20` is the full Debian-based image (over 1GB before your application is even added). `COPY . .` before `npm install` busts the dependency-install cache on every single source change, exactly as Part 1 described. `npm install` (not `npm ci`) doesn't strictly honor the lockfile, so a rebuild weeks later can silently resolve different transitive dependency versions than the ones actually tested. Installing `typescript` globally is redundant work when it's already a listed `devDependency`, and — critically — the final image still contains the entire TypeScript compiler, all of `devDependencies`, the raw `.ts` source, and (if there's no `.dockerignore`) potentially a stray `node_modules/` copied straight from the host. None of that is needed to run `node dist/index.js`. A realistic size for this image: **well over 1GB**.

**After — proper multi-stage:**

```dockerfile
# ---- build stage ----
FROM node:20-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# ---- runtime stage ----
FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY --from=builder /app/dist ./dist
USER node
EXPOSE 3000
CMD ["node", "dist/index.js"]
```

(Node's official images ship a pre-created, unprivileged `node` user specifically for this pattern — `USER node` drops root before the container ever runs application code, a Session 4.3 topic this Dockerfile is already set up correctly for.)

Here, dependency installation is cached independently of source changes in both stages. The builder stage freely installs `devDependencies` and runs `tsc` — none of that is a size concern, because the builder stage is discarded entirely. The runtime stage starts fresh from `node:20-alpine`, installs *only* production dependencies (`--omit=dev`), and pulls across just the compiled `dist/` folder via `COPY --from=builder`. No TypeScript compiler, no `devDependencies`, no raw source, no leftover build cache. A realistic size for this final image: **roughly 150–200MB** — a 5–8x reduction — with a correspondingly smaller set of installed packages to ever need patching. Since this app is pure JavaScript with no native addons, Alpine's musl libc is genuinely safe to use here; if this were a Node app with a native module built against glibc, `node:20-slim` would be the correct, honest choice instead, per Part 1.

---

## Points to Remember

- **Base image choice sets the ceiling on both size and attack surface** — a full distribution image carries a general-purpose Linux userland your application never uses; `-slim` (Debian, glibc) and Alpine (musl, BusyBox) shrink that, with Alpine's musl libc introducing a real compatibility risk for native/precompiled dependencies that `-slim` doesn't.
- **Docker caches each instruction as a layer, and invalidating one invalidates every layer after it** — order instructions from least-frequently-changed (dependency manifests, installs) to most-frequently-changed (application source) so a routine code change doesn't force a full dependency reinstall.
- **Multi-stage builds use multiple `FROM` statements in one Dockerfile**, with `COPY --from=<stage>` pulling only specific artifacts from an earlier stage — letting a build stage carry compilers and `devDependencies` freely while the final runtime stage never sees any of it.
- **Smaller images matter beyond disk space**: faster pulls in CI/CD and at deploy time, a smaller attack surface (fewer packages to have CVEs at all), and in some platforms, faster cold starts.
- **Four concrete size techniques, roughly in order of impact:** multi-stage builds, minimal base images, `.dockerignore` to keep the build context clean, and combining `RUN` commands specifically where an install-then-cleanup pattern is involved (not as a universal rule).
- **The Core/Pro framing applies here too:** writing a correct multi-stage Dockerfile for a straightforward build step is Core-path fluency; reasoning about exactly which tool or dependency belongs in which stage for a genuinely complex build (a native compiled dependency, a cross-compilation toolchain) is the Pro-path, architect-owned extension this session's project covers.

---

## Quick Check: Fill in the Blanks

1. A `-slim` base image is still built on Debian and uses __________ libc, while Alpine uses musl libc instead — a real compatibility difference for native dependencies, not just a size difference.
2. Docker caches each Dockerfile instruction as a __________, and invalidating one invalidates every one of these after it in the build.
3. `COPY --from=builder` pulls specific files out of an earlier __________ in a multi-stage Dockerfile.
4. A __________ file excludes files (like `node_modules/` or `.git/`) from the Docker build context before any `COPY` instruction runs.
5. Combining multiple `RUN` commands into one genuinely saves image size specifically when the pattern is install-then-__________, since earlier layers are immutable once written.

**Answers:** 1. glibc — 2. layer — 3. stage — 4. `.dockerignore` — 5. cleanup

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-04/session-4.2-quiz.md`](../../assessments/quizzes/week-04/session-4.2-quiz.md) · Answer key: [`assessments/answer-keys/week-04/session-4.2-quiz-answers.md`](../../assessments/answer-keys/week-04/session-4.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through exactly what happens on a rebuild if you `COPY . .` before running your dependency install step — why is that specifically a mistake, layer by layer?"*
2. *"Explain multi-stage builds to someone who's never used them — what problem do they actually solve that a single well-ordered Dockerfile can't?"*
3. *"When would you deliberately choose a `-slim` base image over Alpine, even though Alpine is smaller?"*
4. *"Why does image size matter beyond disk space — name at least two concrete operational reasons?"*
5. *"You see a Dockerfile with ten separate `RUN apt-get install` lines. Is combining them into one always a size win? Explain."*

---

## Core path — guided activity

**Rewrite a Bloated Dockerfile.** You'll take a naive, single-stage Dockerfile for a small TypeScript HTTP service — full base image, wrong instruction order, no multi-stage separation — and rewrite it as a proper multi-stage build, reasoning through the size and attack-surface difference at each step. Full instructions: [`codebase/exercises/week-04/session-4.2/`](../../codebase/exercises/week-04/session-4.2/).

## Pro path — extended challenge

You'll design a multi-stage Dockerfile for a Python service with a genuinely complex build step — a dependency that requires compiling native code against a system library — and justify, in writing, exactly which tools and packages belong in the build stage versus the runtime stage, including the glibc-vs-musl base-image decision from Part 1 applied to a real dependency instead of a hypothetical one.

## What's next

Session 4.3 — **Container Security** — picks up exactly where this chapter's `USER node` line left off: image scanning, minimal base images from a security (not just size) lens, running as non-root by default, and the basics of supply-chain security for container images.
