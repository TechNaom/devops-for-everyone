# Scenario: Observability Rollout Priority for cartwheel-retail

`cartwheel-retail` runs 9 services (see `service-call-graph.json`) behind
`api-gateway`. They already have **metrics everywhere** — every service
has dashboards and alerting for request count, error rate, and latency
percentiles. They have **no structured logging** (free-text log lines,
un-indexed, `grep`-only) and **no tracing at all** (no trace IDs, no span
propagation between services).

Read `incident-timeline.md` in full — it's the real 3-hour outage that
triggered this project: a checkout latency spike where the on-call
engineer, armed with metrics but nothing else, had to manually check
service after service's own dashboard, guessing at the call order, before
eventually SSHing in to grep raw logs by hand and discovering the actual
root cause was a dependency (`legacy-stock-db-proxy`) that didn't even
have a metrics dashboard.

Leadership has approved budget for **one pillar rollout this quarter** —
either tracing or structured logging, company-wide — plus enough extra
engineering time to go deeper on **the three highest-priority services**,
whichever those turn out to be. Not both pillars fully, not all nine
services deeply. Your job is to design the rollout priority order:
**which pillar first, and for which services first** — and justify the
sequencing using this chapter's own reasoning about what each pillar is
actually for.

## What the Core exercise doesn't cover

The Core exercise's `trace_analyzer.py` assumes a trace already exists —
it's built to analyze a completed trace once tracing infrastructure is
already in place. This project is the step *before* that: deciding
whether tracing is even the right thing to build first, for which
services, and what "structured logging" would need to mean at
`cartwheel-retail` to make the next incident's root-cause search
minutes instead of hours.

## Core path vs. Pro path in this session

The Core-path takeaway: given a trace that already exists, self-time
(not raw duration, not depth) identifies the real bottleneck. The
Pro-path judgment: deciding *how to get from "metrics everywhere, nothing
else" to "the next incident like this one gets solved in minutes"* is a
sequencing and prioritization problem with no single script that solves
it — it requires reasoning about the call graph's structure (who's
central, who's a leaf), a real incident's actual timeline (where the
minutes were actually lost), and a real, common resource constraint
(budget for one pillar, deep coverage for three services) that this
project asks you to work through explicitly.
