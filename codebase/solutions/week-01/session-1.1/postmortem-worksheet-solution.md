# Blameless Postmortem Worksheet — Reference Solution

**Incident:** The Checkout Timeout Cascade
**Date completed:** (reference example)
**Author(s):** (reference example)

> This is a reference response, not "the" answer — your wording will and
> should differ. Compare structure and substance: did you separate trigger
> from systemic cause, map at least one gap to each of the Three Ways, and
> propose checkable follow-ups?

---

## 1. What happened (the immediate trigger)

```
A new "express reorder" feature was deployed to 100% of production users at
the same moment a marketing email blast drove roughly 15x the traffic
volume the feature had ever seen in staging. The Inventory Service, sized
for its existing call volume, slowed down under the new load. Checkout's
retry policy (3 retries, no backoff) amplified that load further instead of
backing off, which pushed Inventory Service into full unresponsiveness and
broke checkout for all customers, not just express-reorder users.
```

## 2. Timeline of detection and response

| Time | Event |
|------|-------|
| 8:00 a.m. | Feature deployed to 100% of users, timed to a marketing email blast |
| 8:04 a.m. | Traffic spikes ~15x staging load; Inventory Service begins slowing |
| 8:06 a.m. | Checkout's no-backoff retries begin amplifying load on Inventory Service |
| 8:11 a.m. | Inventory Service fully unresponsive; checkout breaks for all users |
| 8:19 a.m. | Platform on-call notices company-wide error spike and pages Checkout + Inventory (first *human* detection — 15 minutes after the triggering spike) |
| 8:34 a.m. | Checkout disables the feature flag; Inventory recovers over ~10 minutes |

The 15-minute gap between the problem first becoming detectable (8:04) and
a human actually being paged (8:19) is itself a finding — nobody on
Checkout or Inventory had an alert tied to this failure mode; detection
came from an unrelated team's company-wide dashboard, not a purpose-built
signal.

## 3. Systemic analysis — Flow

```
Checkout treated the express-reorder feature as "just another call to an
existing internal API" and optimized its own delivery in isolation, without
looping in the Inventory Service team during design or review -- even
though the new feature was, in effect, a new dependent workload on a
service Checkout doesn't own. Marketing's email-send schedule was set
completely independently of the engineering deploy calendar, so a
predictable high-traffic event (a marketing blast) collided with an
unrelated high-risk event (a full-rollout deploy of new code) with nobody
owning the combined risk of both happening at once. Both are the same
failure pattern: each team optimized its own piece of the system without
anyone accountable for the seams between them.
```

## 4. Systemic analysis — Feedback

```
Staging's traffic generator hadn't been updated to reflect real production
patterns in over a year, so a full week of passing staging tests produced
false confidence -- it was feedback of the wrong shape for the failure that
actually occurred (traffic volume and concurrency, not functional
correctness). A load test approximating realistic peak concurrency in CI,
gating the merge, would have surfaced the Inventory Service slowdown before
any production traffic was at risk. A canary rollout (5-10% of users first,
instead of 100% at once) would have contained the blast radius to a small
fraction of customers and given the team a chance to catch the problem
before the full-traffic exposure. And no dashboard or alert tied to
Inventory Service's health was visible to the Checkout team before this
incident -- the first real signal came from a company-wide dashboard
watched by an unrelated team, 15 minutes after the underlying problem
started, rather than a targeted alert reaching the right people within
seconds of Inventory Service's latency degrading.
```

## 5. Systemic analysis — Continual Learning

```
This is explicitly the second incident in five months involving retry
behavior against Inventory Service. The first time, the fix was scoped
narrowly to the one caller involved (manually adding backoff logic to that
specific feature) rather than treating "callers can overwhelm Inventory
Service with unbounded retries" as a shared, systemic risk. That's a
strong signal the organization's postmortem process isn't currently
routing lessons anywhere beyond the team that happened to be involved --
the Checkout team had no way to have known about the first incident's
root cause, because the fix and the learning stayed local to one team
instead of becoming a shared standard (e.g., a required backoff policy,
or a circuit breaker owned by Inventory Service itself, protecting it
from any caller regardless of which team writes it).
```

## 6. Concrete follow-up items

1. Add a circuit breaker / rate limiter to Inventory Service itself, so it is protected from any single caller's retry storm regardless of which team writes that caller's retry logic — owned by the Inventory Service team, not re-implemented per caller.
2. Add a load test to CI, using a traffic profile refreshed from real production data at least quarterly, that gates merges to any service making calls to Inventory Service — specifically checking behavior under a realistic peak-concurrency spike, not just functional correctness.
3. Require new-to-production features with unknown traffic profiles to launch via canary (5–10% of users, with an automatic rollback trigger tied to error-rate and Inventory Service latency alerts) rather than a 100% rollout, especially when timed to a known traffic-driving event like a marketing send.
4. Establish a shared calendar (or a lightweight coordination check) between marketing send schedules and engineering deploy/rollout schedules, so a full-traffic rollout and a traffic-driving campaign are never both landing at the same moment without anyone aware of the combined risk.
5. When a postmortem finding is caused by a systemic issue with a shared dependency (like Inventory Service's retry-storm vulnerability), route the fix to the owning team of that shared dependency, not just the caller involved in this specific incident — and track whether the second incident of the same underlying type occurring is itself treated as an escalation signal.

## 7. One-sentence summary for leadership

```
Inventory Service had no protection against being overwhelmed by a caller's
retries, and this is the second time in five months a caller's retry
behavior has threatened it -- the fix needs to live in Inventory Service
itself, not in each individual caller, and this incident should be the one
that finally makes that fix organization-wide.
```
