# Deprecation Plan Solution: vertex-analytics

This is a reference — full reasoning, not just a ranked list. Real teams
could land on a slightly different specific top-3 list; what should match
is the *shape* of the reasoning: an unaudited model does not get to be
called "safe to retire" regardless of how long it's been superseded or
how well everything else about it looks, and a long migration soak time
is not a substitute for actually running the dependency audit —
`pricing-model-v3` had months of healthy soak behind it and that alone
didn't prevent the incident.

## Part 1 — Ranking and the top 3

| Model | Criticality | Audit completed? | Audited consumers | Migration soak (months) | Priority rank | Why |
|---|---|---|---|---|---|---|
| **email-subject-optimizer-v1** | low | **Yes** | 1 | 20 | **1** | Lowest-risk profile on every axis: low criticality, audit completed with no surprises, single consumer already migrated, longest soak of any candidate. The cleanest case in the portfolio. |
| **sentiment-tagger-v1** | low | **Yes** | 5 (audit surfaced 2 more than believed) | 18 | **2** | Low criticality, audit completed and — importantly — the 2 unaccounted-for consumers it surfaced (a QA dashboard, an internal reporting export) have already been notified and migrated. The audit did exactly what it's supposed to do here: this is what "safe" looks like *after* a real audit closes the gap, not a model that never had a gap. |
| **churn-predictor-v1** | low | **Yes** | 1 | 8 | **3** | Low criticality, audit completed, single consumer already migrated. Ranked behind the other two only because its migration soak (8 months) is shorter — still comfortably enough to be confident, but the thinnest margin of the three "clean" candidates. |
| fraud-scoring-v1 | high | **No** | — (unaudited) | 3 | 4 | Disqualified this year: no dependency audit has run at all, on a high-criticality model, with only 3 months of soak on its replacement — the same short soak window `pricing-model-v3` had when `pricing-model-v2` was retired. Two separate red flags, not one. |
| warehouse-routing-v1 | high | **No** | — (unaudited) | 14 | 5 | Disqualified this year for the same core reason as fraud-scoring-v1 — no audit has ever run — despite a long soak. A long soak proves the replacement is stable; it proves nothing about who else might still be calling the old endpoint, which is exactly the question `pricing-model-v2` got wrong. |
| credit-risk-scoring-v1 | high | Yes | 6 (audit surfaced 2 more than believed) | 6 | 6 | Audited, but the audit surfaced an *unresolved* blocker: a compliance archival job with a 7-year regulatory retention requirement on the model's own scoring logs. High criticality and a short 6-month soak compound the risk. This is not a "keep auditing" problem like the other two disqualified models — it's a "resolve the retention question before this can even be scheduled" problem. |

**Top 3 to retire this year, in order: `email-subject-optimizer-v1`,
`sentiment-tagger-v1`, `churn-predictor-v1`.** All three share the two
non-negotiable properties this ranking treats as gating, not just
scoring: a completed dependency audit with every consumer accounted for
and migrated, and a migration target that's been the champion long
enough to be trusted. Criticality and audit completeness matter more
than raw soak time as tiebreakers — email-subject-optimizer-v1 and
sentiment-tagger-v1 both outrank churn-predictor-v1 on soak time, but all
three would have made the cut on audit-completeness and criticality alone
even if their soak times were swapped around within this low-criticality
group.

## Part 2 — What disqualifies the other 3 this year

1. **`fraud-scoring-v1`**: no dependency audit has ever been run. Its
   `believed_consumer_count` of 2 is exactly the kind of unverified team
   memory that turned out to be wrong for `pricing-model-v2` — the
   platform team believed they knew of 2 consumers there too, and the
   real number was 4. The specific blocker is not "wait longer," it's
   "run the audit" — and it can happen this year on its own timeline,
   just not in time to also clear notice-period and decommission steps
   before year end alongside the top 3.
2. **`warehouse-routing-v1`**: same blocker as `fraud-scoring-v1` — no
   audit has ever run — but on a high-criticality routing model with 14
   months of soak on its own replacement, making it the most overdue
   audit in the portfolio, not the least risky. Long tenure as a
   superseded model is not evidence of safety; it's evidence the audit
   has been skippable for over a year without consequence yet, which is
   a description of luck, not process.
3. **`credit-risk-scoring-v1`**: the audit is done, but it surfaced a
   compliance archival job with a 7-year regulatory retention
   requirement on the model's scoring logs that hasn't been resolved.
   The blocker here isn't "audit the consumers," it's "get sign-off from
   compliance on what retiring the serving endpoint does and does not
   allow to happen to 7 years of logs" — a data-retention question this
   worksheet's Part 4 treats as a distinct step from decommissioning the
   endpoint itself.

## Part 3 — Notice period and dependency-audit timing

1. **Minimum notice period:** at least 30 days, announced through a
   channel every consumer team is *required* to watch — an internal
   service catalog entry, a deprecation ticket filed against every known
   consumer team with a due date, and an automated warning header on API
   responses from the model being deprecated — not a Slack message in a
   channel the owning team happens to be in. `pricing-model-v2`'s
   two-week, Slack-only notice failed on both dimensions: too short to
   guarantee every consumer team even saw it, and posted somewhere
   `revenue-forecast-dashboard`'s owning team had no reason to be
   watching.
2. **Dependency audit timing: before, always.** The entire
   `pricing-model-v2` incident is a direct consequence of announcing a
   shutdown date based on team memory ("we're aware of 2 consumers")
   instead of an actual audit. Running the audit before announcing means
   the announcement itself can be targeted — every real consumer team
   gets a direct notice, not just a general one — and it's the only way
   to know the "2 known consumers" number is wrong before it costs a
   3-hour-20-minute outage to find out.
3. **A model with an incomplete audit does not get a sunset date this
   year, full stop**, regardless of leadership pressure. The audit is
   not a formality to rush through in parallel with an already-announced
   shutdown date — its entire value is in running *before* any date is
   set, so the notice can go to the right people. Announcing a date and
   auditing "in the background" during the notice period recreates
   exactly `pricing-model-v2`'s failure, just with a task called "audit"
   nominally on someone's list while the deadline pressure that made it
   get skipped stays exactly the same.

## Part 4 — Verified decommission and data retention

1. **"Decommission verified" has to mean confirming serving capacity is
   actually gone** — the load balancer target group has no healthy
   backends, the endpoint returns nothing (not even a slow, degraded
   response) when called, and this is checked *after* the sunset date,
   not assumed from "we stopped assigning engineers to it." The platform
   team's exact failure with `pricing-model-v2` was treating "stopped
   active development" as equivalent to "tore down serving capacity" —
   the target group was never actually removed, which is exactly why
   `legacy-batch-pricing-job` kept getting real, successful responses for
   11 days. Verification has to be an explicit, checked step with its
   own owner and its own confirmation — not an assumption inherited from
   the fact that a shutdown date came and went.
2. **No — decommissioning the serving endpoint and deleting the model's
   artifacts/logs are two different actions on two different
   timelines**, and `credit-risk-scoring-v1` is exactly the case that
   proves why they have to be separate steps. Tearing down serving
   capacity (so the endpoint can't be called anymore) can happen on the
   deprecation schedule's timeline. Deleting the underlying artifacts,
   training data, and logs has to follow whatever retention policy
   actually applies — here, a 7-year regulatory retention requirement
   that has nothing to do with whether the model is still serving
   traffic. A real deprecation process needs a documented data
   retention/deletion policy as its own explicit checklist item,
   distinct from "is the endpoint down," precisely so a team doesn't
   default to "we retired it, so we deleted everything" and accidentally
   destroy records a compliance obligation required them to keep.

## Part 5 — General rules

1. **Audit completeness is a gate, not a scoring input** — a model with
   an incomplete dependency audit should be disqualified from this
   year's retirement list outright, regardless of how favorably it scores
   on criticality or soak time, because an unaudited "safe to retire"
   claim is not actually a claim about safety, it's a claim about how
   long nothing has gone wrong yet. Criticality and soak time are real
   tiebreakers *among* models that already clear the audit gate — they
   should not be allowed to outweigh a missing audit the way `warehouse-
   routing-v1`'s 14-month soak might tempt someone to argue.
2. **The mistake to avoid is treating "long soak, nothing's broken yet"
   as evidence a model is safe to retire without an audit** — that's the
   exact assumption `pricing-model-v2`'s platform team made, just
   inverted (they trusted the *replacement's* soak time and their own
   memory of consumers, rather than an audit, and both `warehouse-
   routing-v1` and `fraud-scoring-v1` are sitting in this portfolio right
   now as live examples of the same trap, waiting for someone to argue
   "it's been fine this long, let's just schedule it"). The generalizable
   rule: the absence of a known problem is not evidence of a completed
   audit, and only a completed audit should ever move a model onto a
   retirement schedule.
