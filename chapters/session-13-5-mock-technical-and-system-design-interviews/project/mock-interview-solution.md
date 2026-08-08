# Mock System-Design Interview Solution — Worked in Full

A reference answer to `scenario.md`'s prompt: a driver-facing AI
assistant for a logistics company, 3,000 active drivers, sub-2-second
response times, 3-person platform team, 8 weeks to a first version.

## Step 1 — Clarify

1. "Is 'internal systems' route/traffic data, customer/package notes, or
   both?" — assume both, since the prompt implies drivers ask about
   route, customer notes, and package details together.
2. "Is sub-2-second the p50 or p95 bar?" — assume p95, since a
   driver-facing tool needs a consistent experience, not just a fast
   median.
3. "Do all 3,000 drivers use this concurrently at peak, or is usage
   spread through the day?" — assume peak concurrency is a fraction (say
   15%) during shift-start windows, not all 3,000 at once, since drivers
   are on the road, not all querying simultaneously.
4. "Is this read-only (answering questions) or can it take actions (e.g.
   reroute)?" — assume read-only for version one, given the 8-week
   timeline; action-taking is a natural v2 scope expansion, not v1.

## Step 2 — Sketch

Four layers, the same shape corvus-desk uses, adapted to this domain:
(1) a retrieval service over route/customer/package data sourced from
the logistics company's internal systems; (2) an LLM gateway handling
routing, rate-limiting, and caching; (3) a GPU-backed (or
smaller-model, CPU-viable, given the read-only, moderate-complexity
question set) inference layer; (4) a thin mobile-app-facing API,
deployed via IaC + GitOps, with no tool-use/action layer in version
one per Step 1's clarification.

## Step 3 — Go deep

**Latency budget**: with a sub-2-second p95 bar and 3,000 drivers at
partial peak concurrency, the trade-off is between a larger, more
capable model with slower inference and a smaller model with faster,
cheaper inference — for a read-only, retrieval-grounded Q&A use case
(not open-ended reasoning), a smaller model is the right trade-off,
since retrieval quality matters more than raw model size here, and it
keeps inference well inside the 2-second budget with margin for network
and retrieval latency.

**Data freshness**: route/traffic and package-status data change
constantly during a shift, unlike corvus-desk's daily-cadence docs
corpus — the trade-off is between a scheduled reindex (simple, but risks
staleness) and a near-real-time sync from the source systems (more
complex, but matches the data's actual volatility). Given an 8-week
timeline, version one uses a tight scheduled sync (every 5 minutes) with
an explicit freshness metric and alert, the same discipline as
meridian-health's fix, rather than a full real-time pipeline that the
timeline doesn't support.

## Step 4 — Degrade

**Failure mode 1**: the 5-minute sync job fails silently the way
meridian-health's did — mitigation: expose a `data_last_synced_timestamp`
metric and alert if it exceeds 15 minutes (3x the sync interval, giving
one missed cycle room before alerting), the same freshness-observability
pattern this week's case studies established.

**Failure mode 2**: a shift-start traffic spike (many drivers querying
at once at shift start) could overwhelm the inference layer the way
halcyon-retail's flash sale did if autoscaling isn't tuned to the actual
constraint — mitigation: pre-warm capacity ahead of known shift-start
windows (a knowable-in-advance event, the same category Session 13.2's
project reasoning covers) and scale on the resource that's actually
constrained for the chosen model size, not a default metric picked
without checking.

## Step 5 — Cut

1. **Defer**: any action-taking capability (rerouting, updating package
   status) — version one is read-only Q&A; a bounded, allowlisted
   tool-use layer (per Session 13.3's M2 pattern) is a clearly-scoped v2
   addition once the read-only path is proven.
2. **Defer**: a full real-time data sync pipeline — version one's
   5-minute scheduled sync with a freshness alert is a defensible,
   buildable-in-8-weeks substitute, with the real-time pipeline as a
   documented next phase, not a silently-dropped requirement.

## Self-check

Step 3's latency-budget answer: number (2-second p95, "smaller model"),
trade-off ("between a larger... and a smaller model"), failure mode
(implicitly the latency-budget miss, though a stronger version would
name it directly — e.g. "risks blowing the 2-second bar under load").
Step 4's answers both contain a number (15 minutes, "3x"), a named
mitigation as the trade-off's counterpart, and an explicit failure mode
each (silent sync failure, traffic-spike cascade) — this step passes the
Core exercise's three checks cleanly, illustrating the standard the
whole answer should be held to.
