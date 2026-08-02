# Scenario: Designing Instrumentation for answer-svc

`answer-svc` is a small service that answers user questions: it checks a
cache, falls back to a database lookup, and calls an LLM to generate an
answer when needed &mdash; the same three operations this session's Core
exercise simulates in `request_log.json`. Today, `answer-svc` has metrics
(a request-latency panel and an error-rate panel, both per-service, not
broken down by operation) and logs (completely unstructured free text,
one hand-written sentence per call site, no consistent fields at all).

On 2026-07-14, that combination cost the on-call team 45 minutes to
diagnose an incident that a properly instrumented service should have
taken under 5. Read both given files in order:

1. **`incident-postmortem.md`** — the actual incident, in detail: what the
   dashboards showed, what they couldn't show, and exactly what the
   engineer had to do by hand to find the root cause.
2. **`unstructured-logs-sample.txt`** — a representative excerpt of
   `answer-svc`'s actual log output during that incident, so you can see
   firsthand why "grep for ERROR and eyeball adjacent lines" was the only
   option available.

## The task

Design the structured-logging schema and golden-signal dashboard
`answer-svc` needs so that the next version of this exact incident is a
5-minute investigation, not a 45-minute one — and be explicit about what
you're deliberately choosing **not** to instrument, given that
instrumentation has real overhead (Sub-topic 3 of the lesson). A schema
that logs everything, at maximum granularity, on every request isn't a
correct answer to this project — it's the same mistake in the other
direction, and a real answer has to justify its restraint as carefully as
its coverage.

## What you already know about answer-svc's operations

`answer-svc` performs the same three operation types as this session's
Core exercise fixture:

- **`cache_check`** — fast (sub-millisecond to a few ms), rarely fails.
- **`db_lookup`** — tens of milliseconds typically, occasionally fails.
- **`llm_call`** — hundreds of milliseconds to multiple seconds normally
  (this is expected, per Sub-topic 4 — not a symptom on its own), carries
  a real per-call cost based on token count, and is the operation that
  failed repeatedly during this incident specifically.

You do not need to write code for this project — `instrument_service.py`
already exists as a reference for what a per-operation structured log
line and a golden-signals computation can look like mechanically. This
project is the design work one level up: deciding exactly which events
get logged, which fields belong on each one, which four (or more) numbers
belong on the dashboard, what should page someone automatically, and what
you're intentionally leaving out.

## Core path vs. Pro path in this session

The Core-path takeaway: given a fixture that already has structured data,
implement the mechanics — emit consistent log lines, compute the golden
signals, correlate by request ID. The Pro-path judgment: starting from a
*real* service's current unstructured mess and a *real* incident that
mess made expensive, design the schema and dashboard from scratch,
including the harder call of what's not worth instrumenting at all.
