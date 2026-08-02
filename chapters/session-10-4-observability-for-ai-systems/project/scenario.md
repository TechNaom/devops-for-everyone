# Scenario: The Complete AI-Specific Observability Dashboard and Alerting Policy

`support-copilot`, the same customer-support LLM service from the Core
exercise, has been live for a year. Over that year it had four real
incidents — none of them caught quickly, all of them caught eventually by a
human noticing something by accident or by chance, none of them caught by
the monitoring config that was actually running at the time.

## The monitoring config that was live during all four incidents

[`current_monitoring_config.json`](current_monitoring_config.json) is a
completely ordinary golden-signals setup: error rate, blended overall
latency, and traffic, each with a threshold that pages on-call immediately.
That's it. Its own `known_gaps` field is honest about what's missing — no
cost tracking, no per-model latency breakdown, no drift monitoring, no wired
alert on the quality-proxy signal it already logs, no thumbs-down tracking,
no continuous eval-sampling.

## The four incidents

[`incident_history.json`](incident_history.json) has the full detail. In
short:

| # | Incident | Days to detect | How it was actually caught |
|---|---|---|---|
| INC-1 | Prompt-template bug tripled tokens per request | 14 | The monthly invoice |
| INC-2 | `support-frontier` p99 latency regression hidden by the blended metric | 2 | A support engineer's manual hunch |
| INC-3 | New product line — input drift the model was never trained on | 23 | A customer success escalation, then a manual review |
| INC-4 | Hallucination episode — regeneration-rate proxy suppressed by a UI redesign | 9 | Pure chance, during an unrelated transcript audit |

Every single incident was real, and every single one was invisible to the
config that was actually running. This is the same story Session 10.4's
lesson tells with its own worked scenario, four times over, with four
different specific signals each catching (or, in INC-4's case, almost not
catching) a different failure mode.

## What this project asks you to do

Design **`support-copilot`'s complete AI-specific observability dashboard
and alerting policy** — the one that, if it had been live a year ago, would
have caught all four incidents on day one instead of after 2, 9, 14, and 23
days respectively. That means, for each incident: which specific signal
would have caught it, what threshold that signal needed, and whether
catching it should mean an immediate page or a daily-review item — plus
general rules that generalize past these four specific incidents, and an
honest reckoning with INC-4's hardest lesson: the proxy signal that should
have caught the hallucination episode didn't, because it was silently
broken by an unrelated UI change nobody thought to check.

## Core path vs. Pro path in this session

The Core-path takeaway: given a day-by-day metrics time series, three
independent anomaly detectors — token cost, per-model latency, quality
proxy — each catch a distinct AI-specific failure mode a traditional
dashboard misses. The Pro-path judgment: turning "we could compute these
signals" into an actual alerting policy means deciding real thresholds, real
severity tiers (page vs. daily review), and confronting the fact that a
single proxy signal can silently fail in a way that looks identical to
"nothing's wrong" — which is exactly what INC-4 is built to force you to
reckon with.
