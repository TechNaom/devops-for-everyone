# Scenario: The DevSecOps Rollout Plan for brightpay

`brightpay` is the payments company from this session's lesson. After the
`checkout-api` incident &mdash; 340 blocking findings, 6-hour merge times,
47 suppression comments a week &mdash; the security team redesigned its
policy: a small curated blocking rule set evaluated against net-new code
only, plus always-block secret scanning, plus advisory for everything
else. `checkout-api` now runs on that policy, and it works: median
time-to-merge is back to 43 minutes, suppression comments are down to
4/week.

Leadership wants the same fix applied everywhere. `brightpay` has 10 other
services (see `service-security-baseline.json`) still running on the old
model &mdash; either no scanning at all, or a full default ruleset with
nothing curated. **Your job is to design this quarter's rollout plan.**

## What's actually available this quarter

- **Secret scanning, always-block, can go out to all 10 services
  immediately.** Unlike SAST, it requires no per-service tuning &mdash; a
  hardcoded credential is a hardcoded credential regardless of which
  service it's in, and (per this session's lesson) it should always block,
  net-new or not. There's no reason to delay this one.
- **Deep SAST/SCA curation is expensive per service** &mdash; it means
  shadow-running the full ruleset for two weeks, measuring the real
  false-positive rate in that specific codebase, and building a curated,
  net-new-only blocking rule set from the results, the same process that
  fixed `checkout-api`. The security team has bandwidth to do this deeply
  for **exactly 3 of the 10 remaining services** this quarter. The other 7
  stay on advisory-only scanning (visible, non-blocking) until their turn
  comes in a future quarter.
- **A central security team of 3 people** cannot personally triage every
  advisory finding across 10 teams &mdash; the same bottleneck that
  produced `checkout-api`'s 190-item override backlog. Part of this
  quarter's plan has to include staffing security champions.

## What the Core exercise doesn't cover

The Core exercise's `gate_check.py` assumes a policy already exists and
classifies findings against it for one service. This project is the step
before that: deciding **which services get a tuned policy first**, and
**how the organization staffs itself** to keep that policy from decaying
back into the same alert-fatigue failure mode `checkout-api` already went
through once.

## Core path vs. Pro path in this session

The Core-path takeaway: given a policy, `classify_finding` correctly sorts
findings into block vs. advisory, applying the always-block secret
exception before anything else. The Pro-path judgment: deciding *which
three services get that policy built for them first*, out of ten with
different blast radii, different incident histories, and different PR
volumes &mdash; and building the staffing model that keeps the other seven
from becoming next quarter's `checkout-api` &mdash; has no single script
that answers it. It requires reading the baseline data for risk signals,
weighing them against each other, and making a real, limited-budget
decision in writing.
