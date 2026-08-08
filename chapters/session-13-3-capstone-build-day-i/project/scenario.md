# Scenario: Build Your Own M1 and M2

This session's lesson gave you corvus-desk's own reference build for M1
(core service, provisioned and deployed) and M2 (bounded agent tool-use).
**Your job now is to build your own M1 and M2** — either corvus-desk's,
following this chapter's reference build as closely or loosely as makes
sense for your setup, or your own capstone's equivalent milestones, using
the reference build's structure and reproducibility discipline as the
standard to build against.

## What's actually at stake

- **This is the session where your capstone becomes something that
  actually runs**, not just a scoped idea (Session 13.1) or a designed
  policy (Session 13.2). A capstone that's only ever existed as a
  document is not ahead of wave-9's failure mode — it's the same failure
  mode, just not yet exposed.
- **The reproducibility discipline is the actual hard part.** Getting a
  service running once, by hand, on a cluster is the easy 80%. Making it
  reproducible from a clean state — the exact test Sub-topic 4's failed
  team never ran until it was too late — is where the real engineering
  judgment shows up.
- **M2's tool-use layer only counts if the enforcement is real.** A tool
  gateway that trusts the model's own judgment about what it's allowed to
  call isn't infrastructure-layer enforcement, it's application-layer
  hope wearing infrastructure's clothes.

## What the Core exercise doesn't cover

The Core exercise's `drift_detector.py` checks whether a live cluster's
state matches a GitOps source of truth that already exists. This project
is the step before that: **actually building the service, the IaC, and
the GitOps configuration in the first place**, including all the
judgment calls a drift detector can't make for you — what goes in the
Dockerfile, what the Terraform module actually provisions, and how the
tool-call allowlist gets enforced.

## Core path vs. Pro path in this session

The Core-path takeaway: given a GitOps source of truth and a live
cluster, `audit_drift` correctly flags drifted pods, orphaned pods, and
undeployed declarations. The Pro-path judgment: actually building a
service that passes the "delete everything and rebuild from a clean
state" test, and a tool-use layer whose enforcement holds under an
adversarial prompt — has no script that answers it. It requires building
real infrastructure and then actually testing it against the standard
this chapter's failure case never met.
