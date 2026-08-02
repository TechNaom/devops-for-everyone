# Project README: Designing Instrumentation for answer-svc

## Files

- `incident-postmortem.md` — a real (simulated) production incident where
  `answer-svc`'s unstructured logs and blended metrics cost the on-call
  team 45 minutes to diagnose. Read this first.
- `unstructured-logs-sample.txt` — the actual raw log excerpt from that
  incident, so you can see firsthand why "grep and eyeball adjacent
  lines" was the only option available.
- `scenario.md` — the task itself, and what you already know about
  `answer-svc`'s three operation types (cache check, database lookup, LLM
  call) from this session's Core exercise.
- `schema-worksheet.md` — the file you complete: a structured-logging
  schema (which fields on which events), a golden-signal dashboard
  design, and an explicit accounting of what you're deliberately not
  instrumenting.
- `schema-solution.md` — full reasoning and a model design, once you've
  made a genuine attempt at the worksheet.

## How to work through it

1. Read `incident-postmortem.md` in full — pay attention to exactly which
   45 minutes were spent doing what, not just the final root cause.
2. Read `unstructured-logs-sample.txt` — try to actually reconstruct
   which lines belong to the same request yourself, by eye, the way the
   on-call engineer had to. Notice how quickly that gets hard once you
   imagine dozens of concurrent requests interleaving instead of the
   handful shown here.
3. Read `scenario.md` for the task and what's already known about
   `answer-svc`'s operations.
4. Fill in every `___FILL_ME___` in `schema-worksheet.md` — the schema
   table, the dashboard table, the "what not to instrument" table, and
   every direct-answer question.
5. Compare against `schema-solution.md` — it's full reasoning, not just a
   finished table, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Why there's no code to run in this project

This project is deliberately a **written design exercise**, not a coding
task — `instrument_service.py` from the Core exercise already covers the
*mechanics* of structured logging and golden-signal computation. The
harder, less mechanical skill this project is built to teach is the
judgment call one level up: given a real service's current unstructured
mess and a real incident that mess made expensive, deciding exactly which
fields belong on which events, which numbers deserve a dashboard panel
and an alert, and — just as importantly — what's deliberately left out
given real instrumentation overhead. That reasoning doesn't compile or
run; it has to be argued, which is exactly what the worksheet asks you to
do.
