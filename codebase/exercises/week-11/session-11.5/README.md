# Exercise: Token-Cost Attribution Report

**Session:** 11.5 — FinOps for AI
**Format:** Self-paced, stdlib-only Python (plus the `statistics` module) — no live billing API or LLM provider account needed.

## The idea

This chapter argues that one aggregate "LLM API bill" number can't
distinguish a popular, worthwhile feature from a runaway job quietly
burning money — attribution is what makes the bill actionable. This
exercise has you build a small report that turns a raw API usage log into
a per-team, per-feature cost breakdown, and flags any single request whose
cost is a clear statistical outlier against its own team's typical
request cost.

## Files

- `model_pricing.json` — per-model price per million input/output tokens,
  for two models (`gpt-mini`, `gpt-standard`).
- `api_usage_log.json` — 12 simulated requests across three teams,
  including a five-request escalating burst for `agents-platform` that
  mirrors a conversation history growing with every retry-loop iteration.
- `token_cost_report.py` — the script you'll complete. Three `TODO`
  functions are left for you; loading and report printing are done for
  you.

## Your task

Open `token_cost_report.py` and complete the three `TODO` functions:

1. `request_cost(request, pricing)` — return one request's cost in USD,
   rounded to 6 decimals: `(input_tokens / 1,000,000) * input_price +
   (output_tokens / 1,000,000) * output_price`, looked up by
   `request["model"]`.
2. `aggregate_by_team_and_feature(requests, pricing)` — return a nested
   `team -> feature -> {request_count, total_cost}` dict.
3. `detect_anomalies(requests, pricing, multiplier=4.0)` — for each team,
   compute the **median** request cost (not the mean — a mean is skewed
   upward by exactly the outlier you're trying to catch), and flag any
   request costing more than `multiplier * that team's median`.

Once all three are implemented, running:

```
python token_cost_report.py model_pricing.json api_usage_log.json
```

should print a full per-team, per-feature cost breakdown, an aggregate
total, and a "Cost anomalies flagged" section.

## Sample output (from the reference solution)

```
$ python token_cost_report.py model_pricing.json api_usage_log.json
Token-Cost Attribution Report
==============================

agents-platform
  ticket-triage-agent        5 requests   $0.1044

search-team
  doc-search                 4 requests   $0.0019

support-eng
  chat-widget                3 requests   $0.0081

Aggregate spend across all teams: $0.1144
(This one number is exactly what a monthly bill review would show --
 and exactly what it can't tell you which team or feature is behind.)

==============================
Cost anomalies flagged: 1
  - REQ-012 (agents-platform / ticket-triage-agent): $0.061200 vs. team median $0.009600 (threshold $0.038400)
```

Notice that the $0.1144 aggregate total alone never tells you that more
than half of it came from a single request on a single team — only the
per-team breakdown and the anomaly flag make that visible. That's the
whole point of attribution: one number isn't actionable, a broken-down one
is.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-11/session-11.5/`](../../solutions/week-11/session-11.5/)
— run the reference `token_cost_report.py` against the same two files and
confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile token_cost_report.py
python token_cost_report.py model_pricing.json api_usage_log.json
```

The first command should produce no output (syntactically valid). The
second should print the full report above once your three `TODO`s are
implemented — no stack traces.
