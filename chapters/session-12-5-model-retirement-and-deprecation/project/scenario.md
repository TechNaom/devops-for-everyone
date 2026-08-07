# Scenario: Designing a Real Deprecation Process for vertex-analytics

`vertex-analytics` is the company from this session's lesson. After the
`pricing-model-v2` incident — a 3-hour-20-minute outage on
`revenue-forecast-dashboard` from a dependency nobody knew existed, plus
11 days and roughly 4,400 requests of zombie traffic from a legacy batch
job hitting an endpoint everyone believed was already gone — the platform
team ran a real dependency audit after the fact and found 4 total
consumers where they'd only been aware of 2. That audit is now standard
practice. **Your job is to apply it prospectively, before any shutdown
date gets announced.**

## What's actually available this quarter

`vertex-analytics` runs 12 production models across 6 lifecycle pairs
(see `model-portfolio-baseline.json`) — for each pair, a `v1` model that
has already been superseded by a `v2` champion currently serving
production traffic. **Leadership wants to retire exactly 3 of the 6
superseded `v1` models this year** — not all 6 at once, because retiring
a model properly (notice period, dependency audit, decommission
verification, retention policy) takes real platform-team time per model,
the same constraint that made a phased rollout necessary in Session
11.1's project.

For each superseded model, the baseline data tells you:

- **`months_since_superseded`** — how long the `v1` model has been out of
  the champion role.
- **`business_criticality`** — low, medium, or high, inherited from the
  model's domain (a fraud or credit-risk model is high; an email subject
  line optimizer is low).
- **`believed_consumer_count`** vs. **`consumer_audit_completed`** /
  **`audited_consumer_count`** — exactly the gap that broke
  `pricing-model-v2`. Some models have had a real dependency audit run
  against their access logs; some haven't, and their `believed` count is
  still just team memory, unverified.
- **`migration_target_soak_months`** — how long the replacement `v2`
  model has actually been serving as champion. `pricing-model-v3` had
  been in production for months and performing well before the platform
  team retired `pricing-model-v2` — soak time alone did not save them,
  because the failure was in the audit step, not the soak time. Don't
  assume a long soak substitutes for an audit; treat them as two
  separate questions.
- **`notes`** — anything specific to that model's situation: consumers
  already migrated, surprises the audit turned up, unresolved retention
  or compliance obligations.

## What the Core exercise doesn't cover

The Core exercise's `deprecation_tracker.py` assumes a deprecation
schedule already exists — sunset dates already announced, decommission
status already tracked — and checks who's still calling what. This
project is the step before that: deciding **which models are actually
safe to put on a schedule at all this year**, in what order, and what
process has to run for each one before a shutdown date ever gets
announced to anyone.

## Core path vs. Pro path in this session

The Core-path takeaway: given a schedule and a dependency audit,
`find_zombie_traffic` correctly distinguishes "the sunset date passed"
from "the endpoint was actually verified torn down." The Pro-path
judgment: deciding *which three models, out of six candidates with very
different criticality, audit status, and soak time, are actually safe to
put on a retirement schedule this year* — and designing the
notice-period, dependency-audit, and decommission-verification process
that has to run for each one — has no single script that answers it. It
requires reading the baseline data for risk signals, weighing them
against each other, and making a real, limited-capacity decision in
writing.
