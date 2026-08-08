# Scenario: corvus-desk's Autoscaling and Pre-Warming Policy

`corvus-desk` — the capstone thread scoped in Session 13.1 — serves an
LLM-backed retrieval-and-generation workload behind an autoscaled
Kubernetes deployment, the same architectural shape as halcyon-retail's
recommendation service. Nothing about corvus-desk's design so far has
made an explicit autoscaling-metric decision — which means, by default,
it's one Kubernetes tutorial away from making exactly halcyon-retail's
mistake.

**Your job**: design corvus-desk's autoscaling and pre-warming policy
before Session 13.3's Build Day implements it, using halcyon-retail's
incident as the constraint you're designing around.

## What's actually at stake

- **corvus-labs support agents will hit corvus-desk hardest during
  predictable events** — a new product launch driving a ticket surge, a
  known outage elsewhere generating a wave of "is this related?"
  tickets. Some of these are schedulable in advance, the same way
  halcyon-retail's flash sale was; some aren't.
- **corvus-desk's retrieval-and-generation service has the same
  KV-cache-vs-CPU-utilization mismatch available to it as
  halcyon-retail's recommendation service did**, unless the metric
  choice is made deliberately.
- **M1's acceptance bar (Session 13.1) requires the deployment to be
  reproducible from a clean IaC + GitOps state** — whatever autoscaling
  policy you design has to be expressible as code that ends up in that
  same reproducible configuration, not a manual runbook step someone has
  to remember.

## What the Core exercise doesn't cover

The Core exercise's `incident_classifier.py` checks whether a written
analysis of *halcyon-retail's* incident correctly separates root cause
from trigger from contributing factor. This project is the next step:
**applying that analysis to design a different system's policy** —
deciding what metric corvus-desk's own HPA should watch, what threshold
to alert at, and whether/when to pre-warm capacity, defended with the
same rigor the incident report demanded.

## Core path vs. Pro path in this session

The Core-path takeaway: given a set of claims about halcyon-retail's
incident, `audit_statements` correctly flags unsupported claims,
trigger-only "root causes," and mislabeled contributing factors. The
Pro-path judgment: taking the lesson from someone else's incident and
applying it *before* your own system fails the same way — choosing
corvus-desk's actual autoscaling metric, threshold, and pre-warm policy
and justifying each choice against the specific numbers in
halcyon-retail's case study — has no script that answers it.
