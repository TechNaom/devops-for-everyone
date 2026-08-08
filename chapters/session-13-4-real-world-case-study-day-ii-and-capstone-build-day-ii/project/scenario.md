# Scenario: Build corvus-desk's M3 Milestone

M1 and M2 (Session 13.3) got corvus-desk running and reproducible, with
a bounded tool-use layer. **M3 is where you prove it's actually
operable** — observable, secured, and cost-attributed, not just
"working when I look at it."

## What's actually at stake

- **corvus-desk has the identical retrieval-freshness gap
  meridian-health had**, unless M3 closes it deliberately. If corvus-desk's
  own docs corpus goes stale silently, support agents get confidently
  wrong drafted replies with nothing flagging it — a lower-stakes domain
  than clinical protocols, but the exact same structural failure.
- **M3's security requirement isn't a new defense layer** — it's proof,
  in writing, that M2's tool-gateway enforcement actually holds under an
  adversarial test, not just the happy path.
- **M3's cost-attribution bar is a hard 100%.** A real build will
  surface at least one gap — most commonly from a request path that
  doesn't carry a per-request user identity (a scheduled job, a batch
  process) — and the fix has to happen at the source, not by patching
  the report.

## What the Core exercise doesn't cover

The Core exercise's `freshness_and_attribution_auditor.py` checks a
freshness dataset and a usage log that already exist. This project is
the step before that: **actually building the metric pipeline, the
alert, the security verification, and the cost-attribution fix in the
first place.**

## Core path vs. Pro path in this session

The Core-path takeaway: given freshness readings and a usage log,
`audit_platform` correctly flags staleness, missing freshness data, and
unattributed rows. The Pro-path judgment: building the actual
observability/security/cost layer, and tracing a real attribution gap
to its source rather than patching around it — has no script that
answers it.
