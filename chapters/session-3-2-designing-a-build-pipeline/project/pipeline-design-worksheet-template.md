# Pipeline Design Worksheet (Template)

**Session 3.2 Project — fill in every section.** Reference
`monorepo-pipeline-scenario.md` throughout. Be specific — "cache it
better" or "version it properly" are not acceptable answers anywhere on
this worksheet; name the actual mechanism.

---

## Section 1 — What triggers which pipeline

Design the trigger logic so a commit only runs pipelines for the
service(s) it actually affects. Answer:

- What specifically should trigger `orders-api`'s pipeline? `payments-api`'s?
  `notifications-worker`'s?
- What should trigger **all three** pipelines, and why?
- What mechanism would you actually use in a GitHub Actions monorepo
  setup to implement "only run this workflow if these paths changed"?

## Section 2 — Caching: shared vs. per-service

For each of the following, state whether it should be **cached once,
shared across all three services**, **cached per-service**, or **not
cached at all** — and justify each with a one-sentence reason tied to the
lesson's caching principles (expensive to reproduce, deterministic,
detectable invalidation):

1. `shared-schemas`'s own build/install output
2. `orders-api`'s Python dependency cache
3. `payments-api`'s Python dependency cache
4. `notifications-worker`'s Node.js dependency cache
5. Docker base-image layers (the OS + system-package layer, before any
   service-specific code is copied in)
6. Each service's own test results

## Section 3 — Fixing the cache key bug

The scenario describes all three services sharing one Docker base-layer
cache key, which has already caused one build to (apparently harmlessly)
restore a cache entry from a different service. Design the correct cache
key(s) for the Docker layer cache described in Section 2, item 5 —
specifically, what needs to be in the key to make it safe to share
*where sharing is actually a good idea*, while preventing the
cross-service leakage the scenario describes.

## Section 4 — Artifact versioning across three cadences

`orders-api` ships several times a day, `payments-api` ships weekly with
a required manual review, `notifications-worker` ships ad hoc. Design one
consistent artifact-versioning scheme that works for all three without
forcing any of them to change cadence. Answer specifically:

- What does each service's image get tagged with, immutably, on every
  single successful build (regardless of whether that build ever gets
  deployed)?
- How does `payments-api`'s manual compliance review fit into this scheme
  without requiring a rebuild after the review passes?
- What's wrong with `notifications-worker`'s current `:latest`-only
  tagging, concretely, in terms of build-once-deploy-many?

## Section 5 — Ownership

For each fix you proposed above, name who owns it: an individual service
team, or a platform/infrastructure team sitting above all three. Explain
briefly why at least one of your fixes can't reasonably be owned by any
single one of the three service teams alone.
