# Session 11.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

A budget-overrun percentage tells you *that* a team is over budget, but nothing about *why* — and
"why" is what determines the actual fix. This session's own data proves the point: `recommendations`
at `156.4%` of budget isn't evenly distributed spend across the team's workloads, it's `96.8%`
concentrated in one service, `candidate-generation-batch`. A is wrong because stopping at the
aggregate number is exactly the "done technically" trap this session is built around — it tells you
there's a problem without telling you what to actually go fix. C is a false generalization: this
particular case turns out to be a real spend problem (a multi-day retraining run with climbing
GPU-hours), not a tagging problem — the record *is* tagged, correctly, to `recommendations`. D is
wrong on its face: a correctly-attributed budget overrun is exactly the kind of finding a real
dashboard needs to surface, just via a different mechanism (the budget check) than an unattributed
spend flag.

---

**2. Grading guidance — look for:**

- The core point: a single blended team total can be arithmetically correct and still hide the one
  piece of information a platform reviewer actually needs to act — which specific workload is
  driving the spend. This is Week 10's aggregation-hides-detail argument (originally built for
  per-model latency and quality), reused here for cost.
- The specific finding: a per-team-only report would have shown `recommendations` at `$234.66`
  (`156.4%` of budget) with no way to see that `candidate-generation-batch` alone accounts for
  `$227.15` of that (`96.8%`), while `realtime-ranker` — the team's other service — is responsible
  for a comparatively modest `$7.51` (`3.2%`). Without the breakdown, an investigating engineer has
  no lead on where to look.
- Full credit requires naming both the general principle (aggregation can hide the actual driver)
  and the specific number from this session's own data (`candidate-generation-batch` at `96.8%`).

---

**3. Grading guidance — look for:**

- The core point: dismissing an unattributed-spend finding because the absolute dollar amount is
  small misses that the *relevant* comparison is the percentage against the configured warning
  threshold, not a subjective sense of whether the raw number "feels big." `$36.39` is small in
  isolation, but `12.22%` of total cluster spend is more than double the `5.0%` threshold the team
  itself decided was acceptable — the threshold exists precisely so nobody has to make that judgment
  call informally, incident by incident.
- A strong answer connects this to Session 11.5's own worked example: an $18,000 unattributed spike
  was dismissed as an anomaly and absorbed rather than investigated, and it recurred the following
  month specifically because nothing about the underlying attribution gap ever got fixed. The size of
  today's number isn't really the point — the *pattern* (some fraction of every period's spend
  routinely arrives untagged) is the actual problem, and a small instance of it left unaddressed is
  exactly how it becomes a large instance later.
- Full credit requires identifying that the threshold, not a gut sense of dollar magnitude, is the
  correct basis for whether to escalate — and connecting the dismissal instinct back to the 11.5
  incident it structurally repeats.

---

**4. Answer: B**

A team with a budget and zero usage this period is a real, valid state a FinOps report needs to be
able to represent — a team that spent nothing against its allocation is meaningfully different from a
team that doesn't exist in the report at all, and only iterating over teams present in the usage data
would silently conflate the two. A is a false generalization presented as fact — nothing guarantees
every budgeted team has usage in every period, and the function has to be correct even when that
assumption fails. C is wrong: `team_budgets.json` is exactly the source of truth for *which* teams
should appear in the budget-status report, not merely a lookup table consulted after the fact. D
narrows the real reason to an edge case that isn't actually the reason at all — the zero-budget guard
is a separate concern from the zero-usage iteration issue.

---

**5. Grading guidance — look for:**

- The core point: a version that filters out untagged records before computing anything would report
  three teams, each with a clean, defensible-looking budget number — and would have no way to
  represent that `12.22%` of the cluster's real spend (`$36.39`, four usage records) ever existed.
  That report isn't just incomplete, it's actively misleading: a platform team relying on it would
  believe every dollar of cluster spend was fully attributed and accounted for, when in fact more
  than double the acceptable threshold of spend has no owner at all.
- A strong answer notes the compounding risk: because the filtered-out records never reach
  `flag_unattributed_usage` (or that function never gets called at all in this version), there's no
  log line, no report field, no trace that the gap exists — the same silent-exclusion failure mode
  Session 11.5's own $18,000 unattributed-spike story describes recurring a second time specifically
  because nothing surfaced the first occurrence as an actionable finding.
- Full credit requires explicitly naming the gap between "the numbers that are shown add up cleanly"
  and "the report reflects the cluster's actual state" — the same "done well vs. done technically"
  distinction Session 10.6 built for a quality SLI a "done technically" build would have skipped
  entirely.

---

**6. Grading guidance — look for:**

- A reasonable, well-argued answer, not a single "correct" pick. A strong case for the
  **unattributed-spend threshold breach** getting the always-escalate treatment: like a live leaked
  credential, unattributed spend has no other mechanism that will ever catch it if this one doesn't —
  there's no team already positioned to notice and self-correct, the way a team over its own budget
  at least has an obvious owner. That structural parallel to secret scanning ("nobody else is
  watching this, so this layer has to catch it every time") is the strongest version of this answer.
- A reasonable alternative argues for a **single-service cost spike within a team**, on the grounds
  that a sudden spike (versus a slow trend) often indicates something actively broken right now (a
  retry loop, a misconfigured job, or even an infrastructure-layer security gap per Session 11.4's
  runaway-loop connection) that gets worse the longer it's unaddressed.
- Full credit requires a clear pick with reasoning tied back to *why* secret scanning gets that
  treatment in 11.1 (no other layer will catch it, and the cost of missing it is unbounded) — not
  just an assertion that one of the three "feels more urgent."

---

**7. Answer: B**

Session 11.2's real point about vaults is that the underlying value isn't in storing something
correctly (encryption at rest), it's in making that thing *actionable* afterward — an audit trail you
can query, a rotation you can trigger centrally, a credential that expires without anyone remembering
to act. Writing the full computed report to `cost_attribution_report.json` reflects the same
underlying principle applied to a cost dashboard: the value isn't that the script "ran correctly" and
printed something to a terminal that only the person who happened to be watching ever saw — it's that
the report becomes a durable, queryable artifact a real dashboard, chargeback process, or downstream
alert could actually consume. A, C, and D are all real implementation details but none of them
reflects the "actionable and attributable, not just correctly stored" principle the question is
asking about.

---

**8. Grading guidance — look for:**

- The core point: Session 11.4's reframe is "stop trying only to prevent a trick, bound what happens
  if the trick succeeds" — infrastructure doesn't try to catch every injection attempt individually,
  it makes sure a successful one can't do much damage. `flag_unattributed_usage` reflects a related
  but distinct version of that idea: rather than trying to catch every individual untagged job the
  instant it's submitted (a scheduling-layer problem, and a much harder one to solve completely), it
  guarantees that *however much* untagged usage slips through, the total is bounded, sized, and
  surfaced as a percentage against a real threshold — nothing can go unnoticed in aggregate, even if
  individual instances go unnoticed as they happen.
- A strong answer names the distinction precisely: 11.4's bound is about *capability* (what a tool
  can do), this session's bound is about *visibility* (what fraction of spend can silently
  accumulate before it's surfaced) — related in spirit (accept that some failure mode will happen,
  design so it can't cause unbounded damage/opacity), not identical in mechanism.
- Full credit requires the "bound the aggregate impact, don't try to catch every individual instance"
  framing, explicitly connected to 11.4's blast-radius reframe.

---

**9. Grading guidance — look for:**

- The core point: `flag_unattributed_usage` is the direct reporting-layer fix — it's what would have
  turned Session 11.5's $18,000 spike from "an anomaly nobody could explain" into "a sized,
  percentage-flagged finding the very first time it happened," giving a platform team something
  concrete to investigate immediately instead of after a second occurrence.
- The distinction: a reporting-layer fix (flagging unattributed spend after the fact) tells you the
  gap exists and how large it is, but doesn't prevent the gap from forming in the first place — a
  scheduling-layer fix (requiring a team tag as a precondition for submitting a job to the cluster at
  all) would prevent untagged usage from ever being possible, which is a stronger guarantee but a
  different, and harder, kind of change (it requires changing how every team submits work, not just
  how the cluster's spend gets reported).
- A strong answer notes the two are complementary, not substitutes: even with a scheduling-layer
  requirement in place, a reporting-layer check is still valuable as a verification that the
  precondition is actually being enforced correctly (a bug in the scheduler's tag validation would
  otherwise go unnoticed) — the same "defense in depth, not either/or" instinct Session 11.1 built for
  blocking vs. advisory security gates.
- Full credit requires identifying `flag_unattributed_usage` specifically, naming the
  reporting-vs-prevention distinction, and noting the two layers are complementary rather than
  redundant.

---

**10. Answer: C**

This mirrors the exact guard Week 10's `_budget_for_sli` built for `allowed_failures` reaching `0`:
a `$0` budget is a legitimate configuration (a team with no allocation this period, say), and the
function has to report a correct, non-crashing result either way — `0.0%` consumed if the team
genuinely spent nothing against it (a true, unremarkable zero-cost state), or an unbounded `inf`%
if there's any actual cost at all against a budget that allows none. A is wrong because a `$0`
budget is a valid state to guard against, not inherently an error to reject. B is wrong because it
collapses two different real outcomes (zero spend vs. any spend) into one number, losing exactly the
distinction the guard exists to preserve. D is wrong for the same reason discussed in question 4 —
silently omitting a team from the report hides a real, reportable state rather than representing it
correctly.
