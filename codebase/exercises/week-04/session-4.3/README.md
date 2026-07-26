# Exercise: Find and Fix the Insecure Dockerfile

**Session 4.3 — Container Security · Core path**

**Requirements:** Docker installed locally (or any environment that can run
`docker build`). No cluster or registry needed for this exercise.

**Time:** ~25–30 minutes.

**Files:** `Dockerfile` (the buggy one — has multiple real issues),
`app.py` and `requirements.txt` (a tiny Flask "billing-api" service — correct,
don't change them), `secrets.txt` (a fake, illustrative secret file — its
presence in the build context is itself part of the bug).

---

## The scenario

`billing-api` is a small internal Flask service. It has a working Dockerfile
— it builds, it runs, `docker run` serves traffic on port 5000. It has also
never been security-reviewed, and it's about to be promoted toward
production. Your job is to review it against everything this session's
lesson covered — non-root users, minimal base images, image scanning, and
baked-in secrets — and fix what you find, the same way a real pre-production
review would.

There are **four distinct, real issues** in this Dockerfile. Don't just patch
symptoms — for each one, be able to explain *why* it's a security problem,
not just that it "looks wrong."

## Task 1 — Build and inspect the image as given

```bash
docker build -t billing-api:insecure .
docker history billing-api:insecure
docker run --rm billing-api:insecure whoami
```

Look closely at `docker history` output and the `whoami` result. One of
those two commands should immediately hand you one of the four issues
without any further digging.

## Task 2 — Find the account problem

The lesson was explicit: unless a Dockerfile says otherwise, a container
runs as root. Confirm that's happening here (Task 1's `whoami` already told
you), then find the *fix*: what instruction, added where, changes this? Pay
attention to ordering — where in the Dockerfile a `USER` instruction goes
matters.

## Task 3 — Find the base-image problem

`FROM ubuntu:18.04` is doing two things wrong at once: it's an outdated,
long-unpatched tag, and it's a full, general-purpose OS image with a shell,
a package manager, and utilities (`curl`, `wget`, `vim`, `git`) the
application itself never uses. Pick a smaller, current, purpose-built base
for a small Python web service, and justify the choice in one or two
sentences — what attack surface does it actually remove?

## Task 4 — Find the missing `.dockerignore`

There's no `.dockerignore` in this project. Run:

```bash
docker run --rm billing-api:insecure ls -la /app
```

What's in there that has no business being inside a production image?
Write a `.dockerignore` that would have kept it out, and rebuild to confirm
it's gone.

## Task 5 — Find the baked-in secret

Somewhere in this Dockerfile, a secret is being set directly as a build-time
`ENV`. That's a problem for two separate reasons: it lands in the image's
layer history *permanently* (visible to anyone who can run `docker history`
or pull apart the image's layers, even after the line is later "removed" from
a newer Dockerfile — old images with old layers still have it), and it means
the same secret value is baked into every environment that image runs in,
with no way to rotate it without rebuilding the image. Confirm this with:

```bash
docker history --no-trunc billing-api:insecure | grep -i DB_PASSWORD
```

Remove the secret from the Dockerfile and from the build context entirely,
and describe (a sentence is enough) how a real deployment would supply that
value instead (an environment variable injected at container-run time by
the orchestrator, or a secret pulled from a secrets manager at runtime —
this session doesn't ask you to build that part, just to name it correctly
instead of baking it in).

## Task 6 — Rebuild and verify all four fixes at once

```bash
docker build -t billing-api:hardened .
docker run --rm billing-api:hardened whoami        # should NOT be root
docker run --rm billing-api:hardened ls -la /app   # should NOT show secrets.txt
docker history --no-trunc billing-api:hardened | grep -i DB_PASSWORD   # should show nothing
docker images billing-api:hardened                  # compare size against :insecure
```

## Debug the Reasoning

Suppose your fixed image still had one, single remaining vulnerability: an
outdated version of a dependency in `requirements.txt` with a known CVE. None
of the four fixes above would have caught that on their own. What's the
missing piece from this session's lesson that would have caught it — and at
what point in the pipeline should it run, and why there specifically rather
than as a manual, occasional check?

## What "done" looks like

- Your hardened Dockerfile builds and runs correctly, serving the same
  `/health` and `/` routes as before.
- `whoami` inside the running container is a dedicated non-root account, not
  `root`.
- `docker history --no-trunc` on the hardened image shows no trace of
  `DB_PASSWORD` or its value.
- `ls -la /app` inside the hardened container does not show `secrets.txt`
  (or a `.git` directory, if you're working from a real git checkout).
- You can explain, in your own words, why each of the four fixes matters —
  not just that you applied them.

## Checking your work

There's no automated grader for a Dockerfile-hardening exercise like this
one — compare your hardened Dockerfile and `.dockerignore` against the
reference solution in
[`codebase/solutions/week-04/session-4.3/`](../../../solutions/week-04/session-4.3/)
once you've made a genuine attempt. It documents the reasoning behind every
fix, not just the finished file.

## Pro path

If you want the harder version of this exercise — designing a full
container-security checklist a team would actually run before promoting any
image to production, and applying it to review a *different* Dockerfile than
this one — see this session's project:
[`chapters/session-4-3-container-security/project/`](../../../../chapters/session-4-3-container-security/project/).
