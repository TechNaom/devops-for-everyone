# Solution: Find and Fix the Insecure Dockerfile

**Session 4.3 — Container Security · reference walkthrough**

This documents the reasoning behind each of the four fixes, not just the
finished `Dockerfile`. Compare this against your own attempt after you've
genuinely tried the exercise yourself.

---

## Fix 1 — Non-root user

**The problem:** the original Dockerfile had no `USER` instruction at all, so
the container's process ran as `root` (UID 0) by default — confirmed by
`docker run --rm billing-api:insecure whoami` printing `root`.

**The fix:**

```dockerfile
RUN groupadd --system appgroup \
 && useradd --system --gid appgroup --no-create-home --shell /usr/sbin/nologin appuser
...
USER appuser
```

**Why it matters:** if this application's Flask dependency (or any future
one) has an exploitable vulnerability, running as root means an attacker who
gets code execution has it as the account with no restrictions at all
inside the container, and is missing none of the root-equivalent privilege
that many real container-escape techniques rely on to reach past the
container boundary. A dedicated, unprivileged account doesn't stop the
application-level bug, but it removes a foothold a large share of escape
techniques specifically depend on.

**Ordering matters:** `USER appuser` has to come after any step that
genuinely needs root (here, none — `pip install` doesn't need root when
installing into the default location for this base image, but if it did,
that `RUN` would need to happen before `USER`) and before `CMD`, or the
final running process would still execute as root regardless of the account
existing.

---

## Fix 2 — Minimal, current base image

**The problem:** `FROM ubuntu:18.04` was doing two things wrong: it's an
old, long-unpatched tag, and it's a full general-purpose OS image carrying a
shell, a package manager, and utilities (`curl`, `wget`, `vim`, `git`) the
application never touches.

**The fix:** `FROM python:3.12-slim` — current, purpose-built for running
Python applications, with a dramatically smaller package footprint than a
full Ubuntu image and no unnecessary CLI tooling installed via `apt-get`.

**Why it matters:** every package in a base image is attack surface. If an
attacker gets any code-execution foothold, a full base image hands them a
shell and download tooling to pivot with, at no extra cost to them. A slim
base image doesn't prevent the original vulnerability, but it narrows what
an attacker can do next. (A distroless-style base — no shell, no package
manager at all — narrows it further still, at the real cost of harder
interactive debugging; `python:3.12-slim` is a reasonable, still-debuggable
middle ground for a session-level exercise.)

---

## Fix 3 — `.dockerignore`

**The problem:** there was no `.dockerignore` in the project, so
`COPY . .` copied everything in the build context into the image —
including `secrets.txt`, and in a real git checkout, `.git`, `__pycache__`,
and any local virtualenv directory too. `docker run --rm
billing-api:insecure ls -la /app` shows `secrets.txt` sitting right next to
`app.py`.

**The fix:** a `.dockerignore` file (see this directory) excluding
`secrets.txt`, `.git`, `__pycache__`, `*.pyc`, `.env`, and virtualenv
directories, plus the Dockerfile-adjacent files that don't need to ship
inside the image itself.

**Why it matters:** `COPY . .` with no `.dockerignore` is one of the most
common, easy-to-miss ways secrets and unnecessary files end up permanently
baked into a shipped image — not through a deliberate mistake, but simply
because nobody told Docker what to leave out.

---

## Fix 4 — Baked-in secret

**The problem:** `ENV DB_PASSWORD=REPLACE_ME_NOT_A_REAL_SECRET_1234` set a
secret directly as a build-time environment variable. `docker history
--no-trunc billing-api:insecure | grep -i DB_PASSWORD` shows the value in
plain text in the image's layer history — permanently, for every copy of
that image layer that ever gets pulled, even if a later Dockerfile version
removes the line (older tags/layers still carry it).

**The fix:** the `ENV DB_PASSWORD=...` line is removed from the Dockerfile
entirely, and `secrets.txt` is excluded from the build context via
`.dockerignore` so there's nothing left to accidentally copy in either.

**Why it matters, and what replaces it:** a real deployment supplies a
value like `DB_PASSWORD` at **container-run time**, not build time — as an
environment variable injected by the orchestrator (a Kubernetes `Secret`
mounted as an env var, for example — Session 5.3 covers this in depth) or
fetched from a dedicated secrets manager (Vault, cloud-provider secret
stores — Week 11 goes deep on secrets management) when the container
starts. That way the value never lives inside the image itself, can be
rotated without rebuilding anything, and isn't visible to anyone who can
pull or inspect the image.

---

## The remaining gap this exercise's Debug question points at

Even with all four fixes applied, nothing above catches a legitimately
outdated, vulnerable *dependency* version sitting in `requirements.txt` —
that's what image **scanning** is for (Part 4 of the lesson), and it needs
to run as an automatic, required CI gate on every build (and on a schedule
against images already in a registry), not as a manual check someone
remembers to run before a release.

---

## Verifying the fixes

```bash
docker build -t billing-api:hardened .
docker run --rm billing-api:hardened whoami                              # appuser, not root
docker run --rm billing-api:hardened ls -la /app                         # no secrets.txt
docker history --no-trunc billing-api:hardened | grep -i DB_PASSWORD     # no output
docker images | grep billing-api                                          # :hardened noticeably smaller than :insecure
```
