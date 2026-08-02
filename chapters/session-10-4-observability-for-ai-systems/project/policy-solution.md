# Policy Solution: The Complete AI-Specific Observability Dashboard and Alerting Policy

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific thresholds; what should match is the
*shape* of the reasoning: each incident needs its own signal category, cost
and latency anomalies are usually safe to page on directly, drift and
quality anomalies need more care before waking someone up, and a proxy
signal needs a second, independent check that it's still alive at all — not
just a check on its value.

## Part 1 — Signal and severity tier per incident

| Incident | Signal | Threshold | Tier | Why |
|---|---|---|---|---|
| INC-1: tripled tokens | `avg_tokens_per_request` vs. a rolling 7-day baseline | > 1.5x baseline, sustained for at least one full hour (not a single spike) | **PAGE** | A 3x, sustained token-cost jump is unambiguous and cheap to verify — there's no meaningful scenario where it's a false alarm worth ignoring, and every hour it goes unpaged is directly, linearly more money spent. Unlike a quality signal, cost is a hard number with no interpretation ambiguity. |
| INC-2: frontier latency regression hidden by blended metric | per-model p99, e.g. `support-frontier` p99 vs. that model's own 7-day baseline | > 1.6x that model's own baseline, sustained 10+ minutes | **PAGE** | A specific model's p99 more than doubling is an infrastructure-shaped problem (the kind Session 10.1's golden signals were built to catch) — it just needs to be measured at the right granularity. Once measured per model, it deserves exactly the same page-worthy treatment a blended latency spike already gets. |
| INC-3: new product line drift | topic/category-segmented regeneration rate or eval score, not the blended number — e.g. regeneration rate computed per detected topic cluster, flagged when any cluster with meaningful volume exceeds 2x the blended baseline | **DAILY_REVIEW**, escalating to PAGE only if a segment's score crosses a much higher, clearly-a-real-problem threshold (e.g. 3.5x) for 3+ consecutive days | Drift is gradual by nature and rarely needs someone woken up at 2 AM the moment it crosses a threshold — the cost of a day's delay is small relative to the cost of paging on-call for a slow-moving trend that needs a person to actually look at a topic breakdown, not just acknowledge an alert and go back to sleep. A daily review with segment-level detail is the right cadence; escalate only if it's still there tomorrow. |
| INC-4: hallucination episode, proxy suppressed | requires TWO things: (a) an eval-sampling process that scores a fixed daily sample of live outputs regardless of any other signal, and (b) a liveness check on the regeneration-rate signal itself (see Part 3) | eval-sample score drop > 1 std dev below its own baseline for 2+ consecutive days => DAILY_REVIEW; confirmed by a second signal => escalate | **DAILY_REVIEW by default, PAGE only on multi-signal agreement** | INC-4 is the case for never trusting one proxy alone. Automated eval-sampling doesn't depend on users clicking anything, so it can't be silently suppressed the way a UI-dependent proxy can — but it's still a sampled estimate, not a certainty, so a single day's dip is reviewed, not paged, and only escalates once a second signal (or two consecutive days) agrees. |

## Part 2 — General rules

1. **Token-cost / per-request cost tracking: compare against a rolling
   7-day average, not a single fixed number from last quarter.** A fixed
   number goes stale the moment normal usage grows (more users, more
   features) — a rolling baseline adapts to genuine growth while still
   catching a sudden multiplier. A tolerance of roughly 1.5x is loose
   enough to avoid paging on ordinary day-to-day variance (a busy Monday,
   a marketing push) but tight enough to catch a 2–3x bug fast — much
   tighter (say, 1.2x) would page constantly on normal noise and get muted
   within a week, which defeats the entire purpose of the alert.
2. **Per-model latency percentiles: each model gets its OWN baseline and
   its own tolerance, and a larger/slower model reasonably gets a looser
   absolute alert floor but the SAME relative tolerance.** A frontier model
   naturally has more latency variance in absolute milliseconds than a fast
   model, so an absolute-millisecond threshold would either be too loose
   for the fast model or constantly tripping for the frontier model. A
   relative multiplier against that model's own baseline (1.5–1.6x, matching
   the Core exercise's `LATENCY_TOLERANCE`) is the fair comparison, because
   it asks "is this model behaving like itself" rather than "is this model
   as fast as a different model with a different job."
3. **Drift monitoring: segment an existing signal by topic/category rather
   than inventing a whole new metric from scratch.** INC-3's blended
   regeneration-rate barely moved because the new product line's questions
   were still a minority of total volume — exactly the same "aggregation
   hides the specific problem" shape as INC-2's latency issue, just applied
   to quality instead of latency. The fix is the same shape too: segment the
   existing regeneration-rate (or eval-score) signal by a topic/category tag
   the model or a lightweight classifier can already produce, and alert per
   segment, not just on the blended total.
4. **Quality-proxy signals: no single proxy should ever page on its own.**
   INC-4 is the direct argument — the one proxy that should have caught it
   was silently broken. A policy that requires agreement across at least two
   independent signals (e.g., a proxy plus a periodic eval-sample, or two
   different proxies moving together) before treating a quality drop as
   confirmed and page-worthy is meaningfully more robust than trusting any
   one signal, because it's very unlikely that two independently-computed
   signals get silently broken by the same unrelated change at the same
   time.

## Part 3 — INC-4's hardest lesson: monitoring the monitor

1. **No, a well-designed regeneration-rate alert alone is not enough — you
   also need a liveness check on the proxy's own baseline VOLUME, not just
   its rate.** A rate-based alert only fires when the rate moves; it says
   nothing about whether the underlying event (a regenerate click) is still
   happening at a normal absolute count at all. Add a second, much simpler
   check: does the raw count of regenerate-button clicks per day stay within
   a normal range of its own historical baseline, regardless of direction?
   If regenerate-click volume itself drops sharply (as it did after the UI
   redesign, whether or not the *rate* looked normal), that's a signal the
   instrumentation path itself may be broken, and it should trigger its own
   review — independent of whatever the rate metric says.
2. **INC-4 being caught by a human manually reading transcripts is a real
   argument for keeping a periodic manual-review layer, not a sign that
   automation failed and should be trusted less generally.** Automated
   signals (eval-sampling, proxies) are the first line because they're cheap
   and continuous; manual review is valuable precisely because it can catch
   a class of problem — an instrumentation gap, a silently-broken proxy, a
   failure mode nobody thought to write a detector for — that no detector
   built in advance can catch, by definition, since nobody knew to look for
   it. A reasonable cadence is a small, fixed sample (10–20 transcripts)
   reviewed by a rotating team member on a weekly basis, not daily (too
   noisy and easy to skip under workload) and not quarterly (too slow — an
   incident like INC-4 could run for months before the next review). Weekly
   would have caught INC-4 in at most 7 days instead of 9 — not perfect, but
   a meaningful, achievable improvement over relying on pure chance.
