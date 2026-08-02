# Project README: Observability Rollout Priority for cartwheel-retail

## Files

- `scenario.md` — the `cartwheel-retail` setup: 9 services, metrics
  everywhere, no tracing, no structured logging, and a budget for adding
  exactly one pillar company-wide plus deep instrumentation for three
  services this quarter. Read this first.
- `service-call-graph.json` — the 9 services and their call relationships
  (`"calls"` arrays), plus each service's incident count over the last 90
  days.
- `incident-timeline.md` — the real 3-hour outage this project is built
  around: a checkout latency spike, an on-call engineer with only
  metrics, and exactly where each of the three hours went.
- `rollout-worksheet.md` — the file you complete: rank all 9 services,
  choose which pillar to roll out first and justify it against the
  incident timeline, then generalize into rules that would hold for
  incidents you haven't seen yet.
- `rollout-solution.md` — full reasoning and a model rollout plan, once
  you've made a genuine attempt at the worksheet.

## The core tension this project is built around

The Core exercise's `trace_analyzer.py` assumes tracing infrastructure
already exists and asks you to find the bottleneck in one trace. This
project asks the question one step earlier: **given metrics but nothing
else, and one real incident's actual timeline, where do you spend limited
engineering budget first** — which pillar, and for which services?
There's no script that answers this; it requires reading a call graph for
structural centrality, reading an incident timeline for where time was
actually lost, and making a real trade-off, in writing.

## How to work through it

1. Read `incident-timeline.md` in full — note exactly which services got
   checked, in what order, and how long each dead end cost.
2. Read `scenario.md` for the full rollout-priority task.
3. Open `service-call-graph.json` and, by hand, count each service's
   fan-in (how many other services list it in their `"calls"` array).
4. Fill in every `___FILL_ME___` in `rollout-worksheet.md` — the per-service
   ranking (Part 1), the pillar sequencing decision (Part 2), and the
   general rules (Part 3).
5. Compare against `rollout-solution.md` — it's full reasoning, not just a
   ranked list, and the comparison itself (where did your reasoning agree
   or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -c "import json; d = json.load(open('service-call-graph.json')); print(len(d['services']), 'services loaded')"
```

This confirms `service-call-graph.json` is valid JSON with all 9 services
present before you start counting fan-in by hand.
