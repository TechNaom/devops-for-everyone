# Project Scenario: Rolling Out `recsys-ranker` v2

**Session 6.4 — Model Serving Patterns, Pro-path project**

## The situation

`recsys-ranker` is a ranking model that decides the order products are shown in on a checkout-adjacent recommendations widget. It's served today as `recsys-ranker` **v1** behind a KServe-style `InferenceService`, taking 100% of production traffic — roughly 4,000 requests/minute at peak, with a current p95 latency of 80ms and an error rate consistently under 0.1%.

A new version, **v2**, has just cleared offline evaluation: it was retrained on three additional months of data and, in offline backtesting against historical traffic, shows a measurable lift in the offline ranking-quality metric the team tracks (NDCG). Offline evaluation is not the same as live traffic, though — the team has been burned before by a model that looked better offline and turned out worse on some live traffic slice that the offline evaluation set didn't represent well.

## What you're asked to design

You are the on-call engineer responsible for rolling `v2` out safely. You are **not** asked to just "turn it on" — you're asked to produce a written rollout plan and a filled-in traffic-split manifest that a teammate could execute from, including exactly what would trigger an automatic rollback and why.

Specifically, you need to design and justify:

1. **A traffic-split progression** — what percentage of traffic `v2` gets first, and the step-up schedule to reach 100%, with a stated minimum evaluation window at each step before advancing.
2. **Concrete, numeric rollback criteria** across at least three categories: an infrastructure-level signal (error rate or latency), a model-quality signal (prediction-distribution drift), and a task-specific business signal (something that reflects whether the *ranking* is actually better or worse, not just whether the server responded).
3. **The monitoring signals that would actually back each rollback criterion** — what's being measured, and how you'd know a threshold was breached in practice, not just that the threshold exists on paper.
4. **A decision on shadow traffic** — would you shadow-test `v2` before starting a live canary at all, given what's already known (a strong offline eval, but a history of live-traffic surprises)? Justify the call either way.
5. **A one-paragraph answer to: "why does none of this reduce to a standard Kubernetes rolling update?"** — tying your answer directly back to the five concerns from Part 1 of the chapter.

## Files to work from

- `inferenceservice-template.yaml` — an `InferenceService`-style manifest with a `TODO` where the canary traffic percentage belongs, and comments marking where your rollback-relevant monitoring would plug in.
- `rollout-plan-template.md` — a structured template for your written plan; fill in every section.

Compare your finished plan and manifest against `solution.md` once you've made a genuine attempt — it includes full reasoning, not just filled-in values.
