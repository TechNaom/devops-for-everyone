# Scenario: Vault Migration & Incident-Response Plan for infer-svc

`infer-svc` is one of five services that currently share a single,
org-wide, never-rotated LLM API key, stored in a `.env.production` file
template copied into each service's deploy pipeline — the same setup this
session's Core exercise fixture simulates as a `location: "env_file_committed"`,
`scope: ["*"]` secret. On 2026-07-21, that combination turned an
accidental public exposure of the key into a 40-minute SEV-1 incident, with
roughly 20 minutes of degraded or unavailable LLM-serving functionality
across all five services. Read both given files in order:

1. **`incident-postmortem.md`** — the actual incident, in detail: what was
   known at each point in the timeline, and exactly what the on-call
   engineer had to do by hand to identify the blast radius and recover.
2. **`leaked-secret-inventory.txt`** — the raw, ad-hoc investigation
   output the engineer actually worked from, so you can see firsthand why
   "grep for the variable name and hope the assumption holds" was the only
   option available.

## The task

Design a **secrets vault migration plan and rotation/scoping policy** for
`infer-svc` and its four sibling services, so that the next version of
this exact incident is a 2-minute non-event, not a 40-minute SEV-1 — and be
explicit about what you're deliberately choosing **not** to rotate
aggressively or migrate first, given that vault migration and short-cycle
rotation both have real operational overhead (client integration work,
the risk of a rotation itself causing an outage if done carelessly, and
engineering time that could go elsewhere). A plan that says "move
everything to the vault today and rotate every secret hourly" isn't a
correct answer to this project — it's the same mistake in the other
direction, and a real plan has to justify its pace and its restraint as
carefully as its urgency.

## What you already know about the five affected services

- **`infer-svc`** — the service whose repo actually leaked the key; the
  primary, highest-traffic LLM consumer of the five.
- **`recommendation-service`** — moderate LLM traffic, also affected in
  both production and staging.
- **`support-bot-service`** — lower LLM traffic, customer-facing.
- **`nightly-summarizer`** — an internal batch job, runs once a day, no
  user-facing impact if briefly unavailable.
- **`dataset-labeler`** — an internal batch job, runs on demand for
  training-data prep, no user-facing impact if briefly unavailable.

You do not need to write code for this project — `audit_secrets.py` from
the Core exercise already exists as a reference for what a sprawl audit,
blast-radius calculation, and rotation-risk report can look like
mechanically. This project is the design work one level up: deciding
migration priority order, a scoping scheme going forward, a rotation
cadence per secret type, and what's deliberately left for later.

## Core path vs. Pro path in this session

The Core-path takeaway: given a fixture that already has structured
inventory data, implement the mechanics — flag sprawl, compute blast
radius, report rotation risk. The Pro-path judgment: starting from a
*real* incident and a *real* set of five services with different traffic
patterns and different user-facing exposure, design the migration plan and
policy from scratch, including the harder call of sequencing and what not
to rush.
