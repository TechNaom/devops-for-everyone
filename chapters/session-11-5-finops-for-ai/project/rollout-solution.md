# Rollout Solution: Showback-to-Chargeback for `ml-shared-gpu`

This is a reference — full reasoning, not just a checklist. Real teams
could land on slightly different specific thresholds or timelines; what
should match is the *shape* of the reasoning: attribution has to be fixed
and validated before either showback or chargeback can mean anything,
showback is the deliberate, lower-stakes phase that builds trust in the
data, and chargeback only starts once specific, disclosed criteria are
met — not on a schedule disconnected from whether the data supports it.

## Part 1 — Fix attribution before anything else

1. **What has to change before any dashboard or billing model can work:**
   Two changes to job submission, both required, neither optional: (a) add
   a required `feature`/`job-purpose` label alongside the existing `team`
   label — right now the cluster can tell you *who* ran a job but not
   *why*, which repeats Part 3 of the lesson's exact problem at one level
   of resolution up; and (b) make the `team` label mandatory at the
   scheduler level (reject submission without it) rather than optional,
   since an optional label that's missing 30% of the time isn't a
   data-quality bug to fix later, it's a structural guarantee that a third
   of the cluster's spend can never be attributed until the label is
   enforced going forward.
2. **Handling the 30% unlabeled jobs:** Going forward, enforce the label
   at submission time (reject the job, don't just warn) — this is the only
   way the 30% number doesn't recur indefinitely. Retroactively, for
   historical unlabeled jobs already run, don't try to reverse-engineer
   attribution after the fact with guesswork — that produces confident-
   looking numbers that are actually unverified, which is worse than
   admitting the gap. Instead, report historical unlabeled spend as its
   own explicit line item ("$X in historical spend, pre-enforcement,
   currently unattributable") rather than silently omitting it or silently
   guessing at a split. An honest gap is more useful than a fabricated
   number that later turns out to be wrong and erodes trust in everything
   else in the dashboard.
3. **Accuracy bars for showback vs. chargeback:** For showback: labels
   present and enforced on 100% of *new* jobs going forward (the
   historical gap is reported separately, not blended in), with spot-check
   validation (manually verify a sample of labeled jobs against actual job
   logs) confirming labels are correct, not just present, at least 95% of
   the time. For chargeback: the same 100% presence requirement, but the
   spot-check accuracy bar needs to be materially higher — real money is
   moving against these numbers, so something like 99%+ verified-correct
   attribution, sustained over a meaningful window (see Part 2, question
   3), not just a one-time spot check. The gap between 95% and 99%+ isn't
   arbitrary caution — it's the difference between "good enough that teams
   trust the number they're looking at" and "good enough that a team's
   actual budget should move because of it."

## Part 2 — Design the showback phase

1. **What each dashboard shows, at minimum:** Per-team, per-feature cost
   broken down the same way the Core exercise's `token_cost_report.py`
   does — not just a per-team total, since `agents-platform` alone runs
   multiple distinct agent features with very different cost profiles, and
   a single team-level number would hide that the same way an aggregate
   cluster-level number hides which team is responsible. Each team's
   dashboard also needs a trend view (is this week's cost higher or lower
   than a trailing baseline, not just an absolute number) and an anomaly
   flag using the same median-based approach from the Core exercise, so a
   team can see for themselves, in near-real-time, if something like the
   original $18,000 spike is happening again in their own usage.
2. **Whether a uniform anomaly threshold makes sense across all six
   teams:** No — a single 4x-median threshold applied uniformly would
   either be too sensitive for `agents-platform` and `growth-experiments`
   (constantly flagging expected experimental spikes as anomalies, which
   trains the team to ignore the alerts entirely — the same "alert
   fatigue" problem Week 10's observability material warns about) or too
   loose for `fraud-detection`'s steady, predictable nightly batch job
   (missing a real anomaly because the threshold was tuned to tolerate
   noisier teams). The right design is a per-team threshold, not a global
   one — `fraud-detection` gets a tight threshold appropriate to its
   steady baseline, while `agents-platform` and `growth-experiments` get a
   wider threshold or, better, a threshold that adapts to their own
   historical variance rather than a single fixed multiplier applied
   everywhere.
3. **How long to stay in showback-only, and what to watch for:** A
   minimum of one full billing cycle (one month) purely to let every team
   actually look at their own dashboard at least once and flag anything
   that looks wrong to them before it ever has budget consequences — this
   is deliberately about giving teams a no-cost opportunity to catch
   attribution errors themselves. What to watch for during that window:
   the number and nature of team-reported "this doesn't match what we
   think we ran" disputes (a high rate here means attribution isn't ready
   for chargeback yet, regardless of what the spot-check accuracy number
   says), and whether the unlabeled/unattributable spend has actually
   trended toward zero now that labels are enforced, not just stayed flat.

## Part 3 — The chargeback transition

1. **Disclosed criteria that justify the move:** Explicitly disclosed to
   all six teams in advance, not decided unilaterally afterward: (a) the
   99%+ spot-check accuracy bar from Part 1 sustained across the full
   showback window, not just hit once; (b) unattributable spend at or near
   zero for new jobs (the historical gap can remain reported separately,
   but new spend shouldn't still be leaking into "unknown"); (c) the
   dispute rate from the showback window below an agreed-on threshold
   (e.g., fewer than one attribution dispute per team over the month); and
   (d) every team has explicitly confirmed, in writing, that their
   dashboard's numbers match their own understanding of their usage for at
   least the final two weeks of the showback window. Moving to chargeback
   without all four is moving on a schedule instead of on readiness — the
   exact mistake that turns chargeback into a trust problem instead of a
   cost-management win.
2. **Handling genuinely shared, unattributable costs:** Cluster-level
   overhead (scheduler infrastructure, shared tooling, idle reserved
   capacity not currently claimed by any job) gets allocated by a simple,
   disclosed formula rather than left unattributed or arbitrarily assigned
   — proportional to each team's cleanly-attributed GPU-hour usage that
   month is the most defensible default, since it scales shared cost with
   actual consumption rather than splitting it evenly regardless of who
   uses the cluster more. The formula itself, not just the resulting
   dollar amounts, gets published to all six teams — a team disputing a
   shared-cost allocation is disputing a known, checkable formula, not an
   opaque number handed down from finance.
3. **Dispute resolution process:** A named adjudicator — not the
   requesting team's own manager, and not finance in isolation, but
   platform engineering (who owns the scheduler and the underlying job
   logs) — reviews the specific job's logs against the disputed
   attribution and makes a documented, published determination within a
   fixed SLA (e.g., 5 business days). While a dispute is open, the
   disputed dollar amount is held out of that team's chargeback total for
   the current cycle rather than charged and refunded later — charging
   first and refunding after a dispute resolves in the team's favor still
   produces the exact "budget got debited for something we didn't cause"
   friction chargeback is supposed to avoid, even if the money eventually
   comes back.
4. **Different treatment for `fraud-detection` vs. the bursty teams:**
   `fraud-detection`'s single steady nightly job is close to a textbook
   chargeback case — highly predictable, easy to attribute cleanly, low
   dispute risk — and can move to chargeback as soon as the general
   criteria are met, with a tight anomaly threshold tuned to its low
   variance. `agents-platform` and `growth-experiments`, given their own
   stated expectation that cost spikes are a normal part of experimental
   work, are a better fit for a **capped or budgeted chargeback** model
   rather than a strict dollar-for-dollar one — e.g., a pre-agreed monthly
   experimentation budget the team is charged against, with spend inside
   that budget not triggering disputes or scrutiny the way an unexpected
   spike on a "supposed to be stable" team's line item would. This isn't
   special treatment for its own sake — it's matching the chargeback
   model's rigidity to how predictable the underlying workload actually
   is, the same principle behind using a per-team rather than a global
   anomaly threshold in Part 2.
