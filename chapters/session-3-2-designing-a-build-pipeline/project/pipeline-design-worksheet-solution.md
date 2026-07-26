# Pipeline Design Worksheet — Reference Solution

**Session 3.2 Project.** Your own wording and exact mechanism choices may
differ — what matters is whether your design addresses the same
underlying risks (unnecessary pipeline runs, unsafe cache sharing,
inconsistent versioning) with a specific, nameable mechanism, not a vague
intention.

---

## Section 1 — What triggers which pipeline

Each service's workflow should use **path-based trigger filters**
(GitHub Actions' `on.push.paths` / `on.pull_request.paths`) scoped to that
service's own directory:

- `orders-api`'s pipeline triggers on changes under `services/orders-api/**`.
- `payments-api`'s triggers on changes under `services/payments-api/**`.
- `notifications-worker`'s triggers on changes under
  `services/notifications-worker/**`.
- **All three** should also trigger on any change under
  `libs/shared-schemas/**`, because that package is a real, direct
  dependency of all three services — a change there can affect all three
  even though none of their own service directories changed. Skipping
  this would mean a breaking schema change ships silently untested against
  two of the three services that depend on it.

This is the fix for the "every commit triggers all three services'
pipelines" symptom — most commits should now trigger exactly one
pipeline, occasionally two or three when the shared library changes.

## Section 2 — Caching: shared vs. per-service

1. **`shared-schemas` build/install output — cached once, shared.** It's
   the same artifact regardless of which service is consuming it;
   rebuilding it independently inside three separate pipelines is pure
   duplication of identical, deterministic work.
2. **`orders-api`'s Python dependency cache — per-service**, keyed on
   `orders-api`'s own lockfile hash. Even though it shares a language with
   `payments-api`, its exact dependency set (and therefore its correct
   cache key) is specific to its own lockfile.
3. **`payments-api`'s Python dependency cache — per-service**, same
   reasoning as above — a shared Python-ecosystem cache keyed generically
   (e.g., just `pip-cache`, ignoring which service's lockfile it's for) is
   exactly the cross-service leakage risk the scenario already describes
   happening with the Docker layer cache.
4. **`notifications-worker`'s Node.js dependency cache — per-service**,
   keyed on its own `package-lock.json` hash — different ecosystem
   entirely from the other two, so there's no meaningful sharing
   opportunity here anyway.
5. **Docker base-image layers — shared where the base image is genuinely
   identical**, e.g., if `orders-api` and `payments-api` both build from
   the same `python:3.12-slim` base with the same OS-package-install
   layer, that specific shared layer is a legitimate caching target. It
   must **not** share a single cache key across services beyond that
   generic base layer, though — see Section 3.
6. **Each service's own test results — not cached at all.** Test results
   are exactly the category the lesson calls out as dangerous to cache:
   a stale hit here means a test that should have run gets silently
   skipped, with no failure signal at all pointing back at the cache as
   the cause. Tests should run in full, every time, for every service.

## Section 3 — Fixing the cache key bug

The scenario's bug is a Docker layer cache key that doesn't distinguish
which service (and which Dockerfile) produced it. The fix: scope the key
explicitly to the service, and only let the *genuinely shared* base layer
be a shared cache entry, structured as two separate cache scopes rather
than one:

- A **shared base-layer cache**, keyed on something like
  `docker-base-${{ hashFiles('docker/base.Dockerfile') }}` — only used for
  a common base image + OS packages layer that's intentionally identical
  and versioned as its own artifact, not per-service Dockerfiles.
- A **per-service application-layer cache**, keyed on something like
  `docker-${{ matrix.service }}-${{ hashFiles(format('services/{0}/requirements.txt', matrix.service)) }}`
  (or the Node equivalent for `notifications-worker`) — this is what
  actually caches each service's own dependency-install and code layers,
  and it can never be restored by a different service's build because the
  service name is baked directly into the key.

This directly closes the leakage the scenario describes: a
`payments-api`-only build can now only ever restore a
`payments-api`-scoped cache entry (plus the intentionally shared base
layer), never an `orders-api`-scoped one.

## Section 4 — Artifact versioning across three cadences

Every service, on every successful build regardless of cadence, gets an
**immutable git-SHA tag** — `orders-api:<sha>`, `payments-api:<sha>`,
`notifications-worker:<sha>` — produced by CI automatically, with no
manual step. This is the build-once artifact and it doesn't care how
often a service actually deploys; a SHA tag exists whether or not that
particular build is ever promoted anywhere.

- **`payments-api`'s manual compliance review** doesn't require a
  rebuild — the review is a gate on *promoting* an already-built,
  already-SHA-tagged image (adding a human-meaningful tag like
  `payments-api:v2.3.0` to the exact image that already passed review,
  the same "build once, tag again at release" pattern from the lesson's
  worked example) rather than a reason to build a second time. This keeps
  "what was reviewed" and "what gets deployed" guaranteed identical.
- **`notifications-worker`'s `:latest`-only tagging is a build-once-
  deploy-many violation waiting to happen**: `:latest` is a floating tag
  that gets silently overwritten by the next build, so there's no way to
  know, days later, which actual commit is currently running in
  production, and no way to redeploy a specific prior version if the
  newest one turns out to have a problem — exactly the ambiguity an
  immutable SHA tag exists to eliminate.

## Section 5 — Ownership

- **Path-based trigger filters (Section 1)** can reasonably be owned by
  each service team individually — it only affects that team's own
  workflow file.
- **The shared-schemas caching and the two-scope Docker cache key
  strategy (Sections 2–3)** cannot be owned by any single service team
  alone: fixing it requires a convention that all three teams (and any
  future service added to the monorepo) actually follow consistently,
  which is exactly the kind of cross-cutting standard a platform team
  needs to own and encode into a shared, reusable workflow template
  (Session 3.5's territory) — otherwise the fourth service added to this
  monorepo six months from now just reintroduces the same bug a fourth
  time.
- **The artifact-versioning scheme (Section 4)** is likewise a
  platform-owned standard, not a per-team choice — if each team is free
  to invent its own tagging convention, you get exactly the inconsistency
  (SHA tags here, hand-incremented versions there, bare `:latest`
  somewhere else) the scenario opens with, and no architect-level
  visibility into "what's actually running where" across the whole
  monorepo.
