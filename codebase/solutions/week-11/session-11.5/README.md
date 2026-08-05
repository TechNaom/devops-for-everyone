# Solution: Token-Cost Attribution Report

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `request_cost(request, pricing)` | Cost in USD for one request, rounded to 6 decimals | Looks up `request["model"]` in `pricing["models"]`, then applies `(input_tokens / 1,000,000) * input_price_per_million_usd + (output_tokens / 1,000,000) * output_price_per_million_usd`. |
| `aggregate_by_team_and_feature(requests, pricing)` | Nested `team -> feature -> {request_count, total_cost}` dict | Sums `request_cost()` per `(team, feature)` pair. This is the attribution step from Part 3 of the lesson — turning one opaque aggregate bill into line items a specific team can actually own. |
| `detect_anomalies(requests, pricing, multiplier=4.0)` | List of flagged requests | Groups requests by team, computes each team's **median** request cost (median, not mean — a mean is far more easily skewed by the very outlier being searched for), and flags any request costing more than `multiplier * median`. |

## Sample input / output

Given this repo's `model_pricing.json` (two models) and `api_usage_log.json`
(12 requests across three teams, including a five-request escalating burst
for `agents-platform` — the fictional runaway-retry-loop pattern Part 4 of
the lesson describes):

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

## Why each team's numbers come out the way they do

- **support-eng / chat-widget — steady, moderate cost.** Three requests, all
  in a similar 2,900–3,100 input-token / 780–820 output-token range, so
  every request costs close to $0.0027 (this is the exact worked example
  from Part 1 of the lesson). Total: $0.0081 across 3 requests. Nothing
  here looks anomalous, because nothing is — this is what a stable,
  predictable feature's cost profile looks like.
- **search-team / doc-search — small, cheap, high-volume.** Four requests
  with short prompts (roughly 500 input tokens) and short responses
  (roughly 150 output tokens), each costing under half a cent. Total:
  $0.0019 across 4 requests — the cheapest team in the report, per request
  and in aggregate.
- **agents-platform / ticket-triage-agent — where attribution earns its
  keep.** Five requests. The first two (`REQ-008`, `REQ-009`) are a normal
  triage-agent baseline: input/output tokens in the low hundreds, costing
  roughly $0.005–0.006 each. `REQ-010` and `REQ-011` show input tokens
  climbing — 2,000, then 6,000 — the shape of a conversation history that's
  growing with every iteration instead of resetting, exactly the mechanism
  Part 4's runaway-retry-loop story describes. `REQ-012` hits 18,000 input
  tokens and costs $0.0612 on its own — more than half of this team's
  entire five-request total. Against this team's own median cost
  ($0.0096), `REQ-012` is more than 6x higher, comfortably clearing the
  4x anomaly threshold, and gets flagged.

Notice what the aggregate number at the bottom of the report — $0.1144 —
does and doesn't tell you. It tells you total spend across all teams. It
does **not** tell you that more than half of that total came from a single
request on a single team, or that this team's cost profile just changed
shape in a way worth investigating. Only the per-team breakdown and the
anomaly flag make that visible — which is the entire argument of Session
11.5's Part 3 and Part 4: one number isn't actionable, attribution is.

## Why median, not mean, for the anomaly threshold

A team's **mean** request cost is pulled upward by the very outlier the
anomaly check is trying to catch — with `REQ-012` included, agents-platform's
mean cost is roughly $0.0209, nearly double its median of $0.0096, simply
because one huge value drags the average with it. The **median** is far
more resistant to a single extreme value, which is exactly the property
needed here: a threshold that isn't itself inflated by the anomaly it's
supposed to detect.

## Verifying this script and its data

```
python -m py_compile token_cost_report.py
python token_cost_report.py model_pricing.json api_usage_log.json
```

Both commands were run against this solution to produce the output above
verbatim (using the given `model_pricing.json` and `api_usage_log.json`
from the exercise directory).
