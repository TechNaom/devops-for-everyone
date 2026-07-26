# Session 4.3: Container Security

**Week:** 4 — Containers Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 4.1 showed you that a container isn't a lightweight virtual machine — it's a regular Linux process, made to *feel* isolated by namespaces (its own view of PIDs, network, filesystem, hostname) and constrained by cgroups (its own resource limits), but running on the exact same kernel as every other container and the host itself. Session 4.2 showed you how to build one well: multi-stage builds, layer caching, keeping images small. This chapter is about the question those two sessions were quietly building toward — if a container is just a process with a disguise, not a hard wall, what does that mean for how much you should trust what's running inside one, and what do you actually do about it?

The honest answer is that container security is not a bolt-on checklist you run once before shipping. It's a small number of load-bearing decisions — who the process runs as, what's in the base image, whether known vulnerabilities get caught before or after production, and how much you trust the images and packages you didn't write yourself — repeated consistently, every build, for every image. This chapter covers exactly those decisions.

---

## Part 1: Why This Is a Genuinely Different Problem

Traditional application security mostly reasons about a single blast radius: if an attacker exploits a bug in your web app, the damage is scoped to what that application's process can do — read its own files, make outbound requests, maybe pivot to a database it holds credentials for. A container adds a second, much less familiar failure surface underneath that one: **the kernel itself is shared**, across every container on the host, plus the host's own processes.

That matters because a "container escape" is not a hypothetical. It's the general name for any bug or misconfiguration that lets code running inside a container's namespaces reach outside them — into another container's filesystem or memory, into the host's process table, or, in the worst case, execute code as the host's own root user. Historically, real escapes have come from a mix of causes: kernel-level vulnerabilities in the namespace/cgroup implementation itself, container runtimes started with excessive Linux capabilities or privileged mode, and host paths or sockets carelessly mounted into a container (a classic one is mounting the Docker daemon's own socket into a container — code inside that container can then ask the daemon on the *host* to start a brand-new, unrestricted container for it, which is effectively a root shell on the host).

The point isn't to memorize an exploit catalog — new vulnerabilities are found and patched continuously, and any specific one you read about today will be old news by the time you're debugging a real incident. The point is the *shape* of the risk: a vulnerability in a normal application is usually contained by the process boundary the OS already enforces. A vulnerability that reaches the container boundary is reaching toward a boundary that's weaker, newer, and shared with everything else on the box. That's why the rest of this chapter is about reducing how much damage is *possible* if something inside a container is compromised, not just preventing the compromise in the first place — defense in depth applied specifically to the layer Session 4.1 told you not to fully trust.

---

## Part 2: Running as Non-Root

Here's an uncomfortable default: unless a Dockerfile explicitly says otherwise, the process inside a container runs as **root** — UID 0. Docker doesn't ask you to opt into this; you have to opt *out* of it. That default exists for a boring reason (early container tooling just inherited whatever the base image's default user was, and most base images default to root for simplicity), not a good one, and it's one of the most common, avoidable misconfigurations in real container deployments.

Why does it matter, given that container root isn't literally host root? Two reasons stack on top of each other. First, root inside the container still has full read/write/execute access to everything the container's own filesystem namespace exposes — every file, every process the container can see, every capability the container was granted. If an attacker compromises your application (an unpatched dependency, an injection vulnerability, anything), running as root means they've compromised it *as the account with no restrictions at all* inside that container, instead of an account that can only touch what the application actually needs. Second, and more seriously: root inside a container is specifically the account an escape vulnerability is most dangerous *from*. Many known container-escape techniques rely on the process already having root-equivalent privileges and specific Linux capabilities inside the container to reach the host; a non-root process is simply missing several of the preconditions those techniques need. Running as non-root doesn't make an escape impossible, but it removes a foothold that a large share of real-world escape techniques depend on.

The fix is a few lines in the Dockerfile, not a redesign:

```dockerfile
RUN groupadd --system appgroup \
 && useradd --system --gid appgroup --no-create-home --shell /usr/sbin/nologin appuser
COPY --chown=appuser:appgroup . /app
USER appuser
```

`USER appuser` is the actual instruction that matters — everything after it in the Dockerfile, and every process started when the container runs, executes as that account instead of root. Note the ordering: `USER` has to come *after* any `RUN` steps that genuinely need root (installing packages, writing to system directories) and before `CMD`/`ENTRYPOINT`, or you've built a non-root image that still runs the app as root. If your application needs to bind to a privileged port (below 1024), that's a real constraint this creates — the usual fix is having it listen on an unprivileged port (like 8080) and letting something in front of it (a load balancer, an ingress controller) handle the privileged port instead, rather than granting the container root just to satisfy a bind() call.

---

## Part 3: Minimal Base Images, Through a Security Lens

Session 4.2 covered image size as a build-speed and storage problem — a smaller image pulls faster, caches better, and costs less to store and transfer. That's true, but it undersells the case: every package sitting in a base image is a **piece of attack surface**, whether or not your application ever calls it.

A full `ubuntu:latest` or `debian:latest` base ships a shell, a package manager, `curl`, text editors, and dozens of other utilities your application never touches. None of that is dead weight from an attacker's perspective — if they get any code-execution foothold inside the container (through your application, not the base image itself), that shell and those utilities are exactly the tools they'd use next: downloading a second-stage payload with `curl`, poking around the filesystem, escalating from there. A minimal base image — a slim variant, or a **distroless**-style image (Google's `gcr.io/distroless/*` family is the best-known example) that ships only your application's runtime and its direct dependencies, with no shell and no package manager at all — doesn't just shrink the image, it removes the tools an attacker would use *after* an initial compromise. There's no `sh` to get a shell in, no `curl` to pull anything else down. It doesn't prevent the initial vulnerability, but it meaningfully narrows what a successful exploit can actually accomplish next.

This is a real trade-off, not a free win — a distroless image with no shell is also harder for *you* to debug interactively (no `docker exec ... sh` to poke around inside a running container), which is exactly the kind of Core/Pro tension this program keeps surfacing: the Core-path move is "use a slim base image, most of the time"; the Pro-path judgment call is deciding, per service, whether the debuggability you're giving up is worth the attack-surface reduction you're getting, and building the observability (Week 10) to compensate for not being able to shell in.

---

## Part 4: Image Scanning as a Required CI Gate

A **vulnerability scanner** for container images does something conceptually simple: it inspects every installed package and its exact version inside an image — OS packages from the base image, and language-level dependencies (a `requirements.txt`, a `package-lock.json`, a Maven dependency tree) baked into later layers — and checks each one against known-vulnerability databases (the CVE system and vendor/ecosystem-specific feeds that track which package versions have disclosed, unpatched, or since-patched security issues). The output is a report: this image contains package X at version Y, and version Y has a known vulnerability of severity Z.

The important design decision isn't whether to scan — almost everyone agrees scanning is worth doing — it's *when*. Scanning occasionally, by hand, right before a big release is far weaker than it sounds, for the same reason Week 3 built CI gates around tests instead of trusting developers to run them manually: a check that depends on someone remembering to run it, under deadline pressure, is a check that reliably doesn't happen at exactly the moment it matters most. The mature answer is the same shape as every other CI gate this program has covered: **scanning runs automatically on every image build, and a result above an agreed severity threshold fails the pipeline**, the same way a failing test suite does. That turns "did we ship something with a known vulnerability" from a question someone has to remember to ask into a property the pipeline enforces by construction.

This also closes a gap that's easy to miss: an image that passed scanning on the day it was built can become vulnerable later, purely because a new CVE gets disclosed against a package version that was already sitting in your registry, unchanged. A mature scanning setup re-scans images already in a registry on a schedule, not just at build time — the vulnerability database is what changed, not your code.

---

## Part 5: Supply-Chain Basics

Zoom out one more level: a container image isn't something you build from scratch. It's built *from* a base image someone else published, layered with packages someone else maintains, often built on a CI system you don't control, using a build process you generally can't fully audit. Every one of those is a potential point where something malicious or simply broken gets introduced upstream of you — a compromised maintainer account pushing a backdoored package version, a base image itself built from a compromised layer, a dependency's dependency (something you never directly chose) carrying the actual problem.

This is exactly the same trust problem the rest of the software supply chain has, applied to containers specifically. The mechanisms the industry has converged on to address it — **image signing** (cryptographically verifying that an image actually came from the publisher it claims to, and hasn't been tampered with in transit or in a registry) and **provenance verification** (being able to trace exactly which source commit, build system, and inputs produced a given image, so "what actually went into this" is answerable rather than assumed) — exist precisely because "I pulled this from a registry and it looked fine" isn't a security posture. This is a genuinely deep topic on its own — Week 11's DevSecOps content covers SBOMs (software bills of materials), dependency scanning, and supply-chain security in real depth. The point to plant here is narrower: treat every base image and every dependency as a trust decision you're making on behalf of whatever runs in production, not a neutral technical choice, and know that signing/provenance tooling exists specifically to make that trust decision verifiable instead of assumed.

---

## A Worked Scenario: Two Compromises, Two Very Different Outcomes

Consider a container running a small internal API, built from `python:3.9` (a base image that hasn't been rebuilt against current package versions in over a year), with no `USER` instruction, so the application runs as root. The application itself has a real, exploitable vulnerability — say, a deserialization bug in an outdated dependency the image was never scanned to catch. An attacker finds it and gets arbitrary code execution inside the container.

Walk through what that attacker actually has, step by step. They're running as root inside the container, so nothing on the container's filesystem is off-limits to them — application source, any config or credentials mounted into the container, all fully readable and writable. The base image is old and full — a real shell, `curl`, package-manager tooling, probably a dozen utilities nobody ever consciously chose to include — so they have everything they need to pull down a second-stage payload and start exploring, without bringing any tools of their own. Because the image was never scanned, this whole chain of outdated packages was sitting there, unnoticed, for as long as the image existed — the vulnerability wasn't unknown to the world, it was just unknown *to this team*, discoverable the moment anyone bothered to check. And because the container is running with root's default capability set, several categories of container-escape technique that specifically require root-equivalent privilege inside the container are on the table — not guaranteed to work, but newly *possible* in a way they wouldn't be otherwise.

Now hold the same application vulnerability constant, and change everything downstream of it. The image is a minimal, current base, rebuilt regularly and scanned on every build so the outdated dependency would have been flagged and blocked before this version ever reached production in the first place — but suppose, for the sake of the comparison, it slipped through anyway. The process runs as a dedicated non-root user. The same exploit still gets the attacker code execution inside the container — that part doesn't change, because the vulnerability is in the application, not the container configuration. But now: there's no shell and no package manager to pivot with. The account they're running as can't write outside the narrow set of paths it was actually given access to. And critically, they're missing the root-level privilege that a meaningful share of real escape techniques depend on to reach past the container boundary at all. The blast radius shrinks from "quite possibly the whole host" to "this one container's application data, contained, until someone notices and rotates it out" — a materially different, and far more recoverable, incident.

Nothing in that comparison prevented the original application bug — that's still a code-level problem someone has to fix. What changed is everything downstream of the compromise: how much an attacker can do with the foothold they got, and how far that foothold can reach. That's the entire argument for treating non-root, minimal images, and CI-gated scanning as standard practice rather than optional hardening — they don't stop the first domino from falling, but they very often stop it from taking the rest of the row down with it.

---

## Points to Remember

- **A container shares the host's kernel** — a container escape or kernel-level vulnerability has a different, often worse, blast radius than a traditional single-process application vulnerability, because the boundary being crossed is shared infrastructure, not just one process's own resources.
- **Containers default to running as root** unless a Dockerfile explicitly adds a `USER` instruction pointing at a dedicated, non-privileged account created earlier in the build — this default is a real, common, and easily fixed risk, not an edge case.
- **Every package in a base image is attack surface**, whether your application uses it or not — a minimal or distroless-style base image measurably shrinks what an attacker can do with a foothold, at the real cost of harder interactive debugging.
- **A vulnerability scanner compares installed package versions against known-vulnerability databases** — it belongs in CI as a required, automatic gate on every build (and re-run on a schedule against images already in a registry), not a manual, occasional check that depends on someone remembering to run it.
- **A container image is built from other people's images and packages** — image signing and provenance verification exist to make that trust decision verifiable instead of assumed; Week 11 covers supply-chain security (SBOMs, dependency scanning) in full depth.
- **The Core/Pro framing applies directly here:** knowing to add `USER`, pick a slim base, and wire a scanner into CI is Core-path fluency every developer needs; deciding the severity threshold that fails a build, choosing distroless versus slim-with-a-shell per service, and owning a signing/provenance strategy across a whole registry is the Pro-path, architect-owned extension.

---

## Quick Check: Fill in the Blanks

1. Unless a Dockerfile adds an explicit __________ instruction, a container's process runs as root by default.
2. A vulnerability scanner compares installed package versions in an image against known-__________ databases.
3. A minimal or __________-style base image ships only an application's runtime, with no shell and no package manager at all.
4. Image scanning should run automatically as a required __________ gate on every build, not a manual, occasional check.
5. __________ and provenance verification exist to confirm an image actually came from the publisher it claims, and wasn't tampered with.

**Answers:** 1. USER — 2. vulnerability — 3. distroless — 4. CI — 5. Image signing

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-04/session-4.3-quiz.md`](../../assessments/quizzes/week-04/session-4.3-quiz.md) · Answer key: [`assessments/answer-keys/week-04/session-4.3-quiz-answers.md`](../../assessments/answer-keys/week-04/session-4.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why is a container escape a fundamentally different kind of risk than a typical application vulnerability?"*
2. *"Why do containers run as root by default, and what's the actual mechanism to fix it?"*
3. *"What does a container image vulnerability scanner actually check, and why does it belong in CI rather than as a manual pre-release step?"*
4. *"Explain the security argument for a minimal or distroless base image, beyond just 'it's smaller.'"*
5. *"What's the container supply-chain problem, in your own words, and what's one real mechanism used to address it?"*

---

## Core path — guided activity

**Find and Fix the Insecure Dockerfile.** You'll be handed a Dockerfile with several real, distinct security issues — a root process, a bloated and outdated base image, a missing `.dockerignore`, and a secret baked directly into a layer — and asked to find and fix each one, then verify the fixed image no longer carries them. Full instructions: [`codebase/exercises/week-04/session-4.3/`](../../codebase/exercises/week-04/session-4.3/).

## Pro path — extended challenge

You'll design a container security checklist a team would actually run before promoting any image to production — covering non-root, scanning, minimal base, and no baked-in secrets — and apply it to review a second, different Dockerfile than the one in the Core exercise, writing up what you'd block on and what you'd let ship with a follow-up ticket.

## What's next

Session 4.4 — **Packaging Large Model Artifacts** — covers the specific challenge of shipping multi-GB model weights inside containers, where the size and security discipline from this week's sessions collide with a genuinely different kind of payload.
