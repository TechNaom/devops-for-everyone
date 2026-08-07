# Lifecycle Policy Solution: Governance for atlas-freight's 8-Model Fleet

This is a reference — full reasoning, not just a table. Real teams could land
on slightly different specific cadence numbers or a different retrofit order;
what should match is the *shape* of the reasoning: gates stay uniform because
they're cheap and reproducibility is non-negotiable, cadence scales with
criticality because the cost of drifting undetected differs by model, and
retrofit priority weighs criticality and volume together rather than either
alone.

## Part 1 — Promotion gate requirements per stage transition

| Transition | Required condition(s) |
|---|---|
| experiment &rarr; candidate | Beats a fixed baseline or the current champion on the metric that matters, AND gets a registry entry with a linked training_run_id, dataset version, and validation metrics. |
| candidate &rarr; staging | Registry entry already exists (from the prior gate); begins shadow deployment (predictions logged, never returned to users) or a small, bounded canary slice of real traffic. |
| staging &rarr; production | Passes an explicit, automated eval gate (Session 12.4) against the current champion — not a subjective "looked fine in staging" — AND a person with the authority to approve production promotion signs off. |
| production &rarr; deprecated | A new champion has cleared the staging &rarr; production gate above; the outgoing model gets a documented rollback window and a list of any known downstream consumers before its `deprecated` clock starts (Session 12.5 covers this in full). |
| deprecated &rarr; retired | A dependency audit confirms no remaining consumers are calling the model, AND serving capacity is actually verified torn down — not just "we stopped actively maintaining it" (again, Session 12.5's exact territory). |

Every transition above requires a *checkable* condition, not a person's
memory or a Slack message — the same principle Part 1 of the lesson argued
matters more than the stage names themselves.

## Part 2 — Re-validation cadence, scaled by criticality

| Model | Criticality | Cadence (days) | Why |
|---|---|---|---|
| eta-predictor | high | 60 | High traffic (4.2M/mo) and high criticality — the model whose original incident is the entire reason this policy exists; a 90-day default was already too loose for it once. |
| route-optimizer | high | 60 | Same criticality tier and comparable volume to eta-predictor — no reason to treat it more loosely. |
| fraud-risk-scorer | critical | 30 | The only `critical`-tier model in the fleet — tightest cadence in the portfolio, independent of its comparatively lower traffic; criticality, not volume, is driving this one. |
| package-damage-detector | medium | 90 | Medium criticality, moderate volume, already has lineage and is well within policy — the default cadence is appropriate. |
| customer-churn-model | medium | 90 | Same tier as package-damage-detector; nothing in the data argues for tightening it further. |
| delay-risk-alerting | high | 60 | High criticality and high volume (2.1M/mo), same tier as eta-predictor/route-optimizer. |
| warehouse-slot-predictor | low | 120 | Low criticality and the lowest volume in the fleet by a wide margin (40,000/mo) — a looser-than-default cadence is defensible because the blast radius of missing a drift window here is small. |
| legacy-pricing-model | medium | 90 | Medium criticality — the default cadence, not tightened, despite being the most stale model in the fleet today; today's staleness is a one-time backlog problem (Part 3), not a reason to change its ongoing cadence. |

**General rule**: cadence should be a function of criticality tier first
(critical: 30 days, high: 60 days, medium: 90 days, low: 120 days), with
volume as at most a tiebreaker within a tier — not a per-model negotiation,
and not driven by how stale a model happens to be *today*. A model being
very stale right now is a backlog signal, not evidence its ongoing cadence
should be different from another model in the same tier; conflating the two
would make the policy a moving target instead of a stable rule.

## Part 3 — Retrofitting the four legacy models

1. **Can you retrofit lineage without taking a model out of production
   first?** Yes, for models where the original training data and code are
   still recoverable — reconstruct the training run *out of band* (in a
   separate registry entry, validated independently), then link it to the
   already-deployed model's registry record without any change to what's
   actually serving traffic. What can and can't be reconstructed differs
   per model: `eta-predictor` and `fraud-risk-scorer` are recent enough
   (promoted within the last 8 months) that git history and data warehouse
   snapshots likely still hold what's needed. `legacy-pricing-model`, at
   300 days stale and the oldest artifact in the fleet, is the most likely
   candidate for data or code that's genuinely no longer recoverable in
   full, and `warehouse-slot-predictor` sits somewhere in between.
2. **Retrofit priority ranking: fraud-risk-scorer, then eta-predictor, then
   legacy-pricing-model, then warehouse-slot-predictor.**
   `fraud-risk-scorer` is the only `critical`-criticality model with no
   lineage in the fleet — the single riskiest combination atlas-freight
   has, regardless of its comparatively modest traffic. `eta-predictor` is
   `high` criticality with the highest traffic in the fleet and is the
   model whose original incident is the entire reason this policy exists —
   leaving it unfixed a second time would be a hard mistake to defend.
   `legacy-pricing-model` and `warehouse-slot-predictor` are both lower
   criticality; between them, `legacy-pricing-model` carries over 10x the
   monthly traffic of `warehouse-slot-predictor`, which breaks the tie.
   With a 4-person team retrofitting roughly 2 per quarter, `fraud-risk-scorer`
   and `eta-predictor` go this quarter; the other two are queued for next
   quarter.
3. **A model where the original data genuinely can't be recovered**: "leave
   it running forever with no lineage" is not acceptable — it's exactly the
   original eta-predictor gap, just accepted permanently instead of by
   accident. The alternative is to retrain a fresh candidate from the
   *current* production model's observed behavior and available recent
   data, register that fresh training run properly, validate it against
   the existing champion's live performance, and promote it through the
   normal gate — accepting a clean, reproducible replacement over an
   unrecoverable, unauditable original, even if the replacement's lineage
   starts today instead of retroactively covering the model's whole
   history.

## Part 4 — General rules, not just this fleet

1. **Cadence should be uniform-by-tier, not scaled per fleet size**:
   criticality tier determines cadence (Part 2's rule), so a fleet growing
   from 8 to 16 models doesn't require redesigning the policy — new models
   simply get assigned a tier and inherit that tier's existing cadence.
2. **Retrofit prioritization should be a standing formula, not a one-time
   ranking**: rank all remaining lineage-less models by criticality tier
   first, monthly volume as a tiebreaker second, and retrofit as many per
   quarter as the platform team's bandwidth allows (roughly 2 per quarter
   at a 4-person team, scaling with team size) — new legacy discoveries
   slot into the existing ranking rather than triggering a fresh ranking
   exercise from scratch.
3. **What the platform team should NOT do**: let a deferred retrofit
   quietly become a permanent one. `eta-predictor` went over a year with no
   registry entry not because anyone decided that was acceptable, but
   because nothing forced a decision either way. The fix is structural: both
   models deferred this quarter go onto a tracked, visible backlog with an
   explicit target quarter — not a verbal intention nobody owns and nothing
   ever revisits.
