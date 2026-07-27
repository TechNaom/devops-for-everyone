# Solution: Rolling Out `recsys-ranker` v2

Reference reasoning for [`../scenario.md`](../scenario.md), filling in
[`../rollout-plan-template.md`](../rollout-plan-template.md) and
[`../inferenceservice-template.yaml`](../inferenceservice-template.yaml).
This is one reasonable, well-justified plan &mdash; not the only correct
answer. Compare your own numbers and reasoning against the *shape* of this
one: a concrete starting percentage, a step schedule with an evaluation
window, numeric rollback thresholds across three categories, real monitoring
signals behind each, an explicit shadow-traffic decision, and a clear
articulation of why none of this is just a rolling update.

---

## 1. Traffic-split progression

- **Starting percentage for v2: 5%.** `recsys-ranker` sits directly
  adjacent to checkout, at ~4,000 req/min peak — a mistake here has real
  business impact, not just an infrastructure blip. 5% (~200 req/min) is
  enough live volume to get a statistically meaningful read on error rate,
  latency, and drift within a short window, without exposing a majority of
  checkout traffic to an unproven model.
- **Minimum evaluation window before stepping up: 30 minutes**, and only
  during a period that includes at least one typical traffic pattern
  variation (not stepping up during an unusually quiet or unusually spiky
  slice of the day) — long enough to accumulate a few thousand v2
  predictions at 5% of 4,000 req/min, short enough that a genuinely bad
  version doesn't stay live all day before the first checkpoint.
- **Full step schedule: 5% → 15% → 35% → 65% → 100%**, re-evaluating for the
  full 30-minute window at each step before advancing, with the option to
  extend any single step's window (never shorten it) if a metric is
  borderline rather than clearly healthy or clearly breached.
- **Justification:** a 5-step, five-fold-ish progression (rather than
  Part 4's simpler 10/25/50/100 example) is justified specifically because
  of the "history of live-traffic surprises" called out in the scenario —
  a team that's been burned before by an offline-strong model that turned
  out worse on live traffic should weight caution over speed on the early
  steps, where the blast radius of a bad decision is smallest, and only
  move in larger jumps (35% → 65% → 100%) once several evaluation windows
  have already come back clean.

## 2. Rollback criteria

| Category | Concrete numeric threshold | What breaching it would look like in practice |
|---|---|---|
| Infrastructure (error rate / latency) | Roll back if v2's error rate exceeds **0.5%** (5x the current v1 baseline of <0.1%) OR v2's p95 latency exceeds **150ms** (v1's baseline is 80ms) for **2 consecutive 5-minute windows** | The canary-slice dashboard shows v2's error-rate or p95-latency line crossing its threshold and staying above it across two back-to-back 5-minute buckets — not a single noisy spike, which is why it's 2 consecutive windows, not 1 |
| Model-quality (prediction-distribution drift) | Roll back if the population-level distribution of v2's output rank-ordering (top-1 item distribution, or a KL-divergence/PSI score between v1 and v2's score distributions on the same live inputs) shifts by more than **3 standard deviations** from the offline-eval baseline distribution | A drift-monitoring job comparing v1 vs. v2 score/rank distributions on identical live inputs (computed at the shadow or canary layer) flags a statistically significant divergence — not "the numbers look a little different," a computed drift score crossing its pre-set threshold |
| Business/task-specific (ranking quality) | Roll back if click-through rate (CTR) on the ranked widget for users served by v2 drops by more than **2 percentage points relative to the v1 control group**, measured over the same evaluation window | The A/B-style dashboard splitting CTR by which model version served the request shows v2's CTR meaningfully below v1's for the matched time window — the same traffic-split infrastructure doubles as the measurement mechanism |

## 3. Monitoring signals backing each criterion

- **Infrastructure:** existing HTTP-level metrics already collected for
  every request — request count, status code, and latency, tagged with
  which model revision served the request (KServe/Knative already exposes
  per-revision request metrics) — alerted on via the same
  error-rate/latency dashboards and alerting rules used for every other
  service, just filtered to the `v2` revision label.
- **Model-quality drift:** a scheduled batch job (running every 5–15
  minutes) that pulls a sample of live inputs, scores them through both v1
  and v2, and computes a distribution-divergence statistic (KL divergence
  or population stability index) between the two score distributions —
  logged as a time series and alerted on the same way an infra metric
  would be, not a one-off manual check.
- **Business/task-specific:** CTR (or add-to-cart rate, whichever the
  product team already tracks for this widget) computed per model
  revision from the same event-logging pipeline the product analytics team
  already uses, joined against which revision served each impression —
  requires no new instrumentation, only slicing the existing metric by
  revision.

## 4. Shadow traffic decision

**Yes — shadow v2 for at least 24 hours before starting the live canary.**
The scenario explicitly notes two facts that point the same direction: v2
cleared offline evaluation with a real NDCG lift (so it's not a coin flip —
shadow traffic isn't being used to catch an obviously broken model), *and*
the team has specifically been burned before by a model that looked better
offline and turned out worse on a live-traffic slice the offline set didn't
represent well (so live-traffic surprises are a known, recurring risk for
this exact team on this exact kind of model). Shadow traffic is the
cheapest possible way to get a first read on that exact risk — running v2
against real, current live traffic and comparing its predictions and
computed drift score against v1's actual served responses, with zero
user-facing risk if it turns out worse. It doesn't replace the live canary
(shadow traffic can't measure CTR, since a shadowed response is never
actually shown to a user), but a clean shadow-traffic drift readout is a
strong, low-cost precondition to clear before spending any real canary
traffic on live checkout-adjacent users at all.

## 5. Why this isn't just a standard Kubernetes rolling update

A standard Deployment rolling update has exactly one notion of "healthy": the
new Pods pass their readiness and liveness probes, and once they do, the
rollout proceeds to completion with no further judgment involved. Every one
of Part 1's five model-serving concerns breaks that assumption here. v2 will
pass every one of those standard checks — it starts, it opens its port, it
returns 200s — while still being a **worse ranking model** in a way none of
that surfaces: a regression on some live traffic slice the offline eval
didn't represent (the exact history this team already has), a subtly
different output distribution that only a dedicated drift computation would
catch, or a CTR drop that no infrastructure metric anywhere would ever
detect on its own. A rolling update also has no concept of a *partial,
controlled, revertible* traffic split — it's a one-way progression from old
Pods to new ones, not a weighted, steppable percentage with a return path
back to 0%. Everything in this plan — the canary percentage, the drift
computation, the CTR comparison, the automatic revert-to-0% path — exists
specifically to cover the gap between "the process is healthy" and "the
model is actually doing its job at least as well as before," which is
precisely the gap a Deployment's rolling update was never designed to close.

## Verified

`inferenceservice-template.yaml` with `canaryTrafficPercent: 5` (this
plan's starting percentage) parses as valid YAML:

```
python -c "import yaml; yaml.safe_load(open('inferenceservice-template.yaml'))"
```

No output — valid YAML, matching the starting percentage and the
`rollback-if` annotation this plan justifies above.
