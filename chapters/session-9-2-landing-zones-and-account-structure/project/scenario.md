# Scenario: Scaling a Landing Zone from 3 to 30 AI Teams

A company's cloud footprint today is small and mostly informal: one
production account, and one sandbox account per AI team, all sitting in two
Organizational Units — `Production` and `Sandbox` — declared in
`current_org_structure.json`. There is no shared GPU account, no
account-vending pipeline with a published turnaround time, and no
`SharedServices` OU at all. New sandbox accounts get created by whoever on
the platform team has time that week, by hand, in the console.

This has worked, sort of, for three teams. The company is about to onboard
27 more AI teams over the next year, all of which will need GPU capacity for
training and fine-tuning. The platform lead has been asked to come back with
a real landing zone design before that growth starts — not a bigger version
of the current ad hoc setup, but a structure that can actually absorb 10x
the number of teams without falling apart the way the current one already
quietly has.

## The current setup already has a shadow account

Run `guardrail_checker.py` against the given `current_org_structure.json`
and `current_account_configs.json`:

```
python guardrail_checker.py current_org_structure.json current_account_configs.json
```

The report comes back clean on guardrail violations — every known account
satisfies its OU's guardrails — but flags one shadow account:
`team-charlie-personal-gpu-demo`. Team Charlie needed GPU capacity for a
demo, the only path anyone told them about was "ask the platform team to
set up a new account," nobody had capacity to do that fast enough, and a
team member spun up an unauthorized account on a personal card instead. It
worked — the demo shipped — and nobody in security knew the account existed
until a monthly expense review flagged an unrecognized cloud vendor charge.
This is this session's "Personal-Card GPU Account" story, except it already
happened once, quietly, at 3-team scale. At 30-team scale, with GPU demand
even higher and the current process no faster, it will not be a one-time
story.

## What actually needs to be designed

Three things, in writing, before the 27 new teams arrive:

1. **An OU structure that scales to 30 teams sharing GPU capacity** — not
   just "more Sandbox accounts," but a structure that accounts for the fact
   that GPU quota pooled across teams is dramatically more useful than GPU
   quota fragmented across 30 individually-too-small per-team allocations
   (Sub-topic 4 of the lesson).
2. **A guardrail-per-OU policy** — what does every OU actually require, and
   why does that requirement level make sense specifically for what that OU
   is for.
3. **An account-vending SLA** — a concrete, published turnaround time for a
   legitimate account or GPU-capacity request, chosen specifically to be
   fast enough that a manager facing a five-day deadline reaches for the
   sanctioned path instead of a personal credit card. A guardrail policy
   with no SLA behind it is exactly the setup that already produced one
   shadow account at 3-team scale — designing stricter guardrails without
   also fixing request speed treats the symptom, not the cause.

## Core path vs. Pro path in this session

The Core-path takeaway: a guardrail checker can tell you, precisely, which
known accounts violate their OU's requirements and which accounts were
never vetted by any OU at all — the account-structure equivalent of a
drift detector. The Pro-path judgment: knowing how to *check* compliance
against an existing landing zone is different from knowing how to *design*
one that will hold up under 10x growth, where the design has to account for
GPU-specific pooling economics and — this is the part a generic OU diagram
never captures — the actual speed of the process teams are supposed to use
instead of working around it.
