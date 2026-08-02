# Scenario: A Game Day for `answer-svc`'s Heavier Rollback Path

`answer-svc` is the same model-serving API from Session 8.1's Pro-path
project, now live for six months. It serves a fine-tuned checkpoint from a
pool of GPU nodes behind a model registry. Three months ago, the team lived
through almost exactly the lesson's "12-Minute Rollback Nobody Had Tested"
story: a newly promoted checkpoint started producing a spike of
low-confidence outputs, the on-call engineer followed the team's existing
(generic, web-service-shaped) runbook, initiated a rollback, and discovered
live — for the first time — that reverting the model version meant
unloading the current weights and re-loading the previous ~40GB checkpoint
onto the serving GPU nodes. Informally, that took somewhere around twelve
minutes, though nobody was timing it carefully during a real outage with
users affected.

The team fixed the immediate outage and wrote a short paragraph about it in
the postmortem's contributing-factors section. What they have **not** done
yet is anything durable: no runbook update with a verified number, no
decision about whether twelve-ish minutes is an acceptable, documented
mitigation time or a problem worth spending GPU budget to fix, and no
check on whether the same gap exists anywhere else in their process (a
stale escalation path, a missing dashboard signal, an untested assumption
about model registry access during an incident).

## What exists today

- **Architecture:** `answer-svc` serves from a primary GPU pool (4 nodes).
  A model registry (separate service) holds the last 5 promoted
  checkpoints, addressable by version tag. There is currently no warm
  standby — only the currently-serving checkpoint is loaded onto the GPU
  nodes at any given time.
- **On-call:** one rotation, `ml-serving`, primary + secondary, 5-minute
  response-time limit (same shape as this session's Core exercise).
- **Runbook:** `answer-svc-generic-incident.md` — written when the service
  first launched, before any model-specific incident had ever happened. It
  describes checking the dashboard, checking recent deploys, and "roll back
  to the previous version via the deploy tool" — with no distinction
  between an app-layer rollback and a model-artifact rollback, and no
  documented expected duration for either.
- **Observability:** golden-signal dashboards (Session 10.2) exist for
  request latency, error rate, and GPU utilization. There is **no**
  dashboard panel showing model-registry operations (checkpoint promotions,
  loads, or their duration) — the 12-minute rollback was invisible on every
  existing dashboard while it was happening; the on-call engineer only knew
  it was still in progress because they were tailing raw logs.

## The task

Design a **game-day plan** that would have found this gap on purpose,
months before the real incident — and, since the real incident already
happened once, design the plan the team should now run to verify the
number, decide what to do about it, and catch anything else the first real
incident might also have been quietly hiding. Then write the **runbook
update** that should exist once the game day confirms what's actually true.

## Core path vs. Pro path in this session

The Core-path takeaway: an incident-response quality report can check a
timeline against on-call policy and flag concrete gaps — a missed
escalation, a missing runbook — after the fact. The Pro-path judgment: a
game day is how a team finds those same categories of gap **before** an
incident forces the discovery, and specifically, how a team designs an
experiment properly (bounded, staged, observed) around a mitigation path
that's structurally different from a typical stateless-service rollback.
Deciding what to inject, how to bound it, what "success" means for the
exercise, and what the resulting runbook needs to say is the real work this
project asks you to reason through.
