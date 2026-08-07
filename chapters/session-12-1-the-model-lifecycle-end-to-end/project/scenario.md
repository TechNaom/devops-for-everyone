# Scenario: Lifecycle Governance Policy for atlas-freight

`atlas-freight` is the logistics company from this session's lesson. After
the `eta-predictor` incident &mdash; 214 days with no re-validation, a
6-hour-40-minute rollback because there was no registered version to roll
back to &mdash; the platform team fixed the immediate gap: every new
production promotion now requires a registry entry, a linked
`training_run_id`, a passing eval gate, and a re-validation cadence.

That fix covers models promoted **from now on**. It does not retroactively
fix the models that were already running in production before the registry
existed. **Your job is to design the governance policy that covers the
whole fleet going forward** &mdash; not just the promotion process for new
models, using `model-fleet-baseline.json`, the full 8-model fleet as of
this quarter's review.

## What's actually at stake

- **4 of the 8 models predate the registry** and have no linked training
  run: `eta-predictor`, `fraud-risk-scorer`, `warehouse-slot-predictor`,
  and `legacy-pricing-model`. Each is still serving production traffic
  today. None of them can currently be reproduced or safely rolled back if
  something goes wrong &mdash; the exact condition that caused the original
  incident.
- **A uniform 90-day re-validation cadence was the emergency fix**, applied
  everywhere as a stopgap right after the incident. The lesson's Sub-topic
  4 already raises the question of whether that's actually the right
  policy for every model in the fleet, given how different these 8 models
  are in criticality and traffic volume.
- **A 4-person platform team** has to actually execute whatever policy you
  design &mdash; retrofitting lineage onto 4 legacy models, defining
  promotion gates per stage transition, and setting (and enforcing) a
  re-validation cadence across a fleet that's expected to roughly double
  in the next 18 months.

## What the Core exercise doesn't cover

The Core exercise's `model_registry_audit.py` assumes a registry and a
deployment log already exist, and flags what's currently wrong. This
project is the step before and after that: **deciding what "wrong" should
even mean per stage transition, how re-validation cadence should be set
per model rather than uniformly, and how to retrofit the 4 legacy models
without disrupting the traffic they're already serving.**

## Core path vs. Pro path in this session

The Core-path takeaway: given a registry and a deployment log,
`audit_fleet` correctly flags orphaned deployments, stale champions, and
missing lineage. The Pro-path judgment: designing the actual governance
policy that decides what should trigger those flags in the first place
&mdash; per-stage promotion gates, a re-validation cadence that accounts
for criticality and volume instead of one number for everyone, and a
rollout plan for retrofitting lineage onto 4 legacy models that are
already live &mdash; has no single script that answers it. It requires
reading the fleet data for risk signals, weighing them against each other,
and making a real, written policy decision.
