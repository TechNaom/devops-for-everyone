# Solution: Container Security Checklist + Review

Reference checklist and a fully worked review of
`notification-worker.Dockerfile`. Compare this against your own attempt
after you've made a genuine one yourself — the point of this project is the
reasoning, not matching this wording exactly.

---

## Reference checklist

### 1. Non-root user

**What to check:** Does the Dockerfile contain a `USER` instruction pointing
at a non-root account, and does it come *after* every `RUN` step that
genuinely needs root, and *before* `CMD`/`ENTRYPOINT`? Confirm with `docker
run --rm <image> whoami` on the built image.

**Pass:** `whoami` reports a dedicated, unprivileged account.
**Fail:** No `USER` instruction at all, a `USER` instruction placed before a
root-requiring `RUN` step, or `whoami` reporting `root`.

### 2. Minimal base image

**What to check:** Is the `FROM` base the smallest, most current image that
still supports the application's actual runtime needs (a `-slim` or
distroless-style variant over a full OS image), and is the tag a specific,
current, still-supported version rather than an old or unpinned `latest`?

**Pass:** A slim/minimal, currently-supported base image tag.
**Fail:** A full general-purpose OS base image, an end-of-life or otherwise
outdated tag, or unnecessary OS packages installed on top of it that the
application doesn't use.

### 3. Image scanning

**What to check:** Is there a CI stage (not part of the Dockerfile itself)
that runs a vulnerability scan on every build and fails the pipeline above
an agreed severity threshold? Is there a recurring scan against images
already sitting in the registry?

**Pass:** A scanning stage exists, gates the build, and re-scans registry
images on a schedule.
**Fail:** No scanning stage at all, a scanning stage that reports but
doesn't fail the build, or scanning that only happens manually/occasionally.

### 4. No baked-in secrets

**What to check:** Does the Dockerfile set any credential-shaped value via
`ENV`/`ARG`, or `COPY` in a file that looks like a secret? Confirm with
`docker history --no-trunc <image> | grep -iE "key|password|token|secret"`.

**Pass:** No secret-shaped values anywhere in the Dockerfile or its layer
history; secrets are supplied at container-run time instead.
**Fail:** Any secret value baked into a layer via `ENV`, `ARG`, or a copied
file.

### 5. Supply-chain basics

**What to check:** Does the Dockerfile pull in code from outside sources in
a verifiable way (a pinned, checksummed release, or an official package
registry) rather than an unverified, unpinned method? The clearest red flag:
piping a remotely fetched script straight into a shell (`curl ... | bash`),
which runs whatever that URL serves *at build time*, with no version pin
and no way to confirm the content wasn't tampered with or silently changed
upstream.

**Pass:** Dependencies come from official package registries or pinned,
checksum-verified releases.
**Fail:** Any `curl | bash` (or `wget | sh`) pattern, or an unpinned
`latest`-style install of a third-party tool with no verification step.

---

## Review: notification-worker.Dockerfile

| Category | Result | Notes / fix |
|---|---|---|
| 1. Non-root user | **Fail** | No `USER` instruction anywhere — the container runs as root. Fix: create a dedicated system account and add `USER` after the `npm install` step, before `CMD`. |
| 2. Minimal base image | **Fail** | `FROM node:14` is both an old, no-longer-actively-supported major version and a full Debian-based image, not a `-slim`/`-alpine` variant. Fix: move to a current, supported Node LTS `-slim` tag (e.g. `node:20-slim` at time of writing, or whatever the current LTS is when this is actually applied). |
| 3. Image scanning | **Fail** | Nothing in this Dockerfile or the (unshown) CI config indicates a scanning stage exists at all. Fix: add a scanning step to CI that fails the build above an agreed severity threshold, per this session's lesson. |
| 4. No baked-in secrets | **Fail** | `ENV API_KEY=REPLACE_ME_NOT_A_REAL_SECRET_5678` bakes the key directly into the image's layer history. Fix: remove the line entirely; supply `API_KEY` as a runtime environment variable injected by the orchestrator or a secrets manager. |
| 5. Supply-chain basics | **Fail** | `curl -fsSL https://get-notify-cli.example.com/install.sh \| bash` fetches and executes an arbitrary remote script at build time, unpinned and unverified — if that URL is ever compromised, or the script silently changes, every future build of this image runs whatever the attacker put there, with no version pin to catch the change. Fix: install the tool from an official package registry with a pinned version, or download a specific, checksum-verified release artifact instead of piping a live URL into a shell. |
| **Extra finding (doesn't map cleanly to any category above)** | **Fail** | `RUN npm install` (rather than `npm ci` against a committed `package-lock.json`) means dependency versions aren't pinned or reproducible — two builds of the exact same Dockerfile, days apart, can silently install different dependency versions. This directly undermines the value of image scanning (Category 3): a scan today tells you almost nothing about what actually gets installed in tomorrow's build unless the installed versions are pinned and reproducible. Fix: commit a lockfile and use `npm ci`, which installs exactly what's pinned rather than resolving fresh ranges on every build. |

## The point of the extra finding

The Core exercise's four issues map neatly onto four named categories. Real
Dockerfiles don't always cooperate that way — the `npm install`-without-a-
lockfile problem here isn't strictly "a secret," "the wrong user," "a
bloated base image," or even squarely "supply chain" in the same sense as
the `curl | bash` finding, but it's still a real security-relevant gap,
because it breaks the *reproducibility* that makes scanning meaningful in
the first place. A checklist that's just a lookup table for four
memorized bugs won't catch this. A checklist built around the underlying
*principles* — who the process runs as, how much surface the base image
carries, whether what got scanned is what actually ships, whether every
input to the build is verifiable — catches it, because "is this build
reproducible enough for scanning to mean anything" falls naturally out of
asking those questions seriously rather than checking boxes.
