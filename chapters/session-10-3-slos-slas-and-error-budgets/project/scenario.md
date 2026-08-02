# Scenario: SLIs, SLOs &amp; an Error-Budget Policy for a Customer-Facing LLM Feature

A team ships `docs-assistant` &mdash; an LLM-backed support chatbot embedded
directly in a SaaS product, answering customer questions by retrieving
product documentation and generating a response grounded in what it
retrieved. It's customer-facing, it's the first thing a confused user
reaches for, and it fails in two structurally different ways:

- **Infrastructure failures** &mdash; the service is down, or too slow to
  answer at all. The Core exercise's `error_budget.py` already handles
  exactly this: an availability SLO, a 30-day window, an incident log of
  outage periods, and a mechanical policy verdict.
- **Quality failures** &mdash; the service responds fast and returns a
  200 OK, but the answer is wrong, ungrounded in the actual documentation,
  or occasionally unsafe. This is this chapter's Sub-topic 4, made
  concrete: a pure latency/availability SLI cannot see any of this at all.

## The two SLOs already on the table

The team already has an availability SLO in place, using exactly the Core
exercise's shape:

```
availability_slo.json:  service "docs-assistant", 99.9% over a 30-day window
                         -> 43.2 minutes of error budget
incident_availability.json: one 25-minute outage on Aug 6
                         (load balancer misconfiguration after a routine
                         node pool upgrade)
```

Following this chapter's Sub-topic 4, the team also stood up a **quality
SLI** &mdash; the percentage of responses that pass an automated
groundedness check against the retrieved documentation &mdash; and set an
SLO for it: **97% of responses pass groundedness, measured over the same
rolling 30-day window.** Because `error_budget.py`'s math is genuinely
SLI-agnostic (it only needs a target percentage, a window, and a log of
periods the SLI was violated), the same script can compute a budget for
this SLI too, treating a sustained dip in groundedness pass rate as an
"incident" the same way a sustained outage is:

```
quality_slo.json:  service "docs-assistant", 97% over a 30-day window
                   -> 1,296 minutes (21.6 hours) of "allowed ungrounded time"
incident_quality.json: two incidents this window --
  INC-Q1: 9.5 hours (570 min) on Aug 9 -- a knowledge-base sync bug
          introduced stale product documentation; groundedness checks
          failed at an elevated rate before the bad sync was rolled back
  INC-Q2: 10 hours (600 min) on Aug 21-22 -- a prompt-template regression
          after a routine model version bump caused a spike in ungrounded
          answers, caught by the nightly eval run and only partially
          mitigated for several hours
```

## Run both through the existing calculator

```
python error_budget.py availability_slo.json incident_availability.json
python error_budget.py quality_slo.json incident_quality.json
```

The availability SLI comes back with a real but moderate warning: about
42% of the month's 43.2-minute budget remains, after one 25-minute
outage &mdash; `BUDGET_LOW`. The quality SLI comes back in far worse
shape: two eval-caught regressions consumed 1,170 of the 1,296-minute
budget, leaving under 10% &mdash; `BUDGET_EXHAUSTED`.

## Why this is harder than the Core exercise

The Core exercise's `error_budget.py` computes one SLO's budget against
one incident log at a time. It has **no concept of combining two SLIs'
budget states into one policy decision for the same service in the same
month.** Right now, nothing stops someone from running just the
availability check, seeing `BUDGET_LOW` (a real but non-critical
warning), and shipping a risky release anyway &mdash; never noticing that
the *quality* budget for the same window is already exhausted. That gap
is exactly what this project asks you to design a policy for: what should
`docs-assistant`'s actual, combined release policy say this month, given
that its two SLIs disagree about how much room is left?
