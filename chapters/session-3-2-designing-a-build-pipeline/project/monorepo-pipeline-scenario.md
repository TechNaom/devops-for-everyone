# Scenario: A Monorepo, Three Services, Three Release Cadences

**Session 3.2 — Designing a Build Pipeline · Pro path**

## The repo

`platform-monorepo` contains:

- **`services/orders-api`** (Python/FastAPI) — the highest-traffic
  service. The team ships to it several times a day; feature flags gate
  most changes so small, frequent deploys are the norm.
- **`services/payments-api`** (Python/FastAPI) — shares the same language
  and much of the same dependency stack as `orders-api`, but touches money
  movement directly. It ships roughly once a week, after an additional
  manual compliance review that the other two services don't require.
- **`services/notifications-worker`** (Node.js) — a background worker
  consuming events and sending emails/SMS. It ships ad hoc, sometimes
  going two or three weeks between releases, sometimes shipping twice in
  one day if an incident needs a fast fix.
- **`libs/shared-schemas`** — a shared package (published internally, not
  to the public internet) containing the event and API schema definitions
  all three services import. A change here can affect all three services
  at once, even if only one service's own code changed in a given commit.

## The pipeline as it exists today (before your redesign)

Right now, there is one CI workflow file per service, copy-pasted from
whichever service was built first (`orders-api`), then lightly edited.
Symptoms the engineering org has started to notice:

- **Every commit triggers all three services' pipelines**, even a commit
  that only touched `services/notifications-worker/` — because none of
  the three workflows actually check which paths changed.
- **`shared-schemas` has no cache of its own.** Every one of the three
  services' pipelines reinstalls it from scratch, from source, on every
  single run — including two Python services separately re-resolving the
  exact same shared dependency tree.
- **All three services currently share one single Docker base-layer
  cache key**, because whoever set it up copy-pasted the cache step
  without changing the key. A `payments-api`-only change has, on at least
  one occasion, restored a cache entry that was actually last written by
  an `orders-api` build — the build still passed (the layer was compatible
  enough not to error), but nobody can currently explain with confidence
  whether that's a coincidence or a hidden problem waiting to surface.
- **Artifact versioning is inconsistent across the three services.**
  `orders-api` tags images by git SHA. `payments-api` tags by a
  hand-incremented version number a team member updates manually before
  each weekly release (already twice forgotten, both times caught in code
  review, not in the pipeline). `notifications-worker` has no consistent
  tagging scheme at all — whoever last touched its Dockerfile tagged it
  `:latest` and nobody has revisited that since.

## Your task

You are the architect asked to redesign the CI setup for this monorepo.
Nobody is asking you to rewrite the three services' actual application
code — only to fix the pipeline design: what runs when, what's cached and
at what scope, and how artifacts get versioned given that these three
services will keep shipping on three genuinely different cadences no
matter what you design.
