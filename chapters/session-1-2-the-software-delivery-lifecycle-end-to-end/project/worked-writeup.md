# Analysis: What the Numbers Suggest (Worked Example)

**Computed from `solution.py`:**

- Deployment frequency: **1.50 deployments/day**
- Lead time for changes: **5.12 hours** (average)
- Change failure rate: **20.0%** (3 of 15 deploys rolled back)
- Time to restore service: **1.89 hours** (average, across rollbacks)

## What this suggests about the team's practice

**Deployment frequency and lead time look healthy in isolation.** Roughly
1.5 deploys a day and a ~5-hour average lead time indicate a pipeline with
real automation behind it — most changes are not sitting in a manual queue
for days, and the team isn't batching changes into rare, large releases.
Compared to DORA's performance bands, this sits closer to "high" than
"low" performer territory on the speed axis alone.

**The change failure rate is the real story here.** A 20% change failure
rate is high — meaning one in five deployments causes an incident serious
enough to require a rollback. That's not a speed problem; it's a safety
problem, and it's worth noticing which three changes rolled back:

- **Add retry logic to payment webhook** — infrastructure-adjacent,
  touching a critical path (payments) directly.
- **Migrate session store to new cache cluster** — an infrastructure
  migration, one of the riskiest categories of change by nature.
- **Refactor order-status state machine** — a structural refactor of
  business-critical logic, not a small, isolated change.

The pattern: all three failures are **larger, structurally riskier
changes**, not routine, small ones. The successful deploys in this dataset
(copy updates, config bumps, small bug fixes) all landed cleanly. That's a
strong signal, not a coincidence — it points toward the test suite and
review process catching problems in small, well-scoped changes reliably,
but not yet catching problems in larger structural changes and
infrastructure migrations before they reach production.

**Time to restore service is reasonably fast (under 2 hours on average),**
which somewhat offsets the high failure rate — when things do break, the
team recovers quickly rather than staying broken for a day. That's a real
strength worth preserving as they work on the failure rate itself.

## What this team should probably do next

1. **Don't slow down the small changes** — the speed metrics on routine
   changes are working; the fix isn't "deploy less often."
2. **Add a distinct process for structurally risky changes** — infra
   migrations and state-machine refactors might benefit from a staged or
   canary rollout (Week 8 covers this), rather than going through the same
   path as a copy update.
3. **Keep investing in fast recovery** — the ~2-hour restore time is
   already a strength; whatever runbook or rollback tooling makes that
   possible should be preserved and applied consistently, especially as
   riskier categories of change get a more careful rollout process.

The general lesson: these four metrics don't just describe *whether* a
team is doing well — read together, they point at exactly *which kind* of
change is causing trouble, which is a much more actionable finding than "our
change failure rate is 20%" on its own.
