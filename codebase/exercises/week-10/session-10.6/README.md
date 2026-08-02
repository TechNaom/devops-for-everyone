# Exercise: `instrument_ai_service.py` — Instrumentation → Golden Signals → SLO → Error Budget, End to End

**Session 10.6 — Week 10 Lab: Mini Build Day**
**Format:** Fill in 3 TODO functions (stdlib only, no real observability backend or LLM API access required) — ~45–60 minutes
**Files provided here:** `instrument_ai_service.py`, `service_request_log.json`, `slo_config.json`

---

## Why this exercise

Every prior session this week built one layer of observability in isolation: what metrics, logs,
and traces are each actually for (10.1); the concrete instrumentation decisions — structured
logging with a request ID, the four golden signals, one span per external call — that make that
theory operational (10.2); the actual math behind SLOs, SLAs, and error budgets, and the
conversations that math enables (10.3); why an AI system specifically needs token-cost tracking,
per-model latency percentiles, and a quality/drift signal on top of everything a normal service
needs (10.4); and how to actually run an incident and a game day once something in this whole
stack breaks (10.5). Today's build is the synthesis — one small tool that reconciles
instrumentation data, golden signals, a per-model breakdown, and error-budget math against a real
SLO into one connected system, the way monitoring a small AI service actually has to work.

There's no `project/` folder for this session — this tool *is* the week's capstone, in the same
spirit as Session 9.6's `model_gateway_router.py` one week ago.

## What you're building

`instrument_ai_service.py` reads two JSON files and produces a full observability report:

- **`service_request_log.json`** — a simulated structured log of 20 requests to a small AI
  service split across two models. Each entry already carries the fields a real instrumentation
  layer would have captured at call time (10.2): `request_id`, `model`, `latency_ms`,
  `input_tokens`, `output_tokens`, `cost_usd`, `queue_depth_at_arrival` (a saturation proxy),
  `success` (bool), and `quality_ok` (bool — a quality-proxy signal, independent of whether the
  request technically succeeded).
- **`slo_config.json`** — `availability_target` and `quality_target`, each a fraction like `0.99`,
  defining this service's first SLO — with both an availability-style SLI and a quality-based SLI,
  exactly as 10.3 and 10.4 argue a real AI service's SLO needs.

Your job is to fill in three functions:

1. **`compute_golden_signals(requests)`** — the four golden signals (10.1, 10.2) across the whole
   batch: traffic, latency (tracked separately for successful vs. failed requests, never blended),
   error rate, and saturation (approximated here by average queue depth at arrival).
2. **`compute_model_breakdown(requests)`** — per-model latency percentiles (p50/p95), token
   totals, cost totals, and quality rate (10.1, 10.2, 10.4) — because a single blended number
   across every model in the fleet can hide exactly the model that's actually driving a problem.
3. **`compute_error_budget(requests, slo_config)`** — error-budget consumption against the SLO,
   computed *twice*: once for the availability SLI, once for the quality SLI (10.3, 10.4). This is
   the whole point of the exercise — a service can look perfectly healthy on the traditional
   availability SLI while quietly burning through its quality SLI's error budget.

Full docstrings for each TODO, including exact expected field names and edge cases (empty
buckets, divide-by-zero guards), are in the starter file itself — read them closely before writing
any code. A `percentile()` helper is provided for you; `compute_model_breakdown` should call it,
not reimplement it.

## The tasks

### Task 1 — Read both input files before writing any code

Open `service_request_log.json` and `slo_config.json` side by side. Which model has the higher
`quality_ok` rate? Which one has the higher latency? Does either model ever actually fail
(`success: false`)? Know what the data actually says before writing a check against it — the
punchline of this exercise only lands if you've noticed the pattern in the raw data first.

### Task 2 — Implement `compute_golden_signals`

The trap here is the same one 10.2 warned about: it's tempting to average `latency_ms` across
*all* requests into one number. Don't — split successful and failed latency into two separate
averages, and handle the case where one bucket is empty (this dataset, in fact, has zero failed
requests — your function needs to return `None` for `latency_failed_avg_ms`, not crash on a
division by zero or silently return `0`).

### Task 3 — Implement `compute_model_breakdown`

Group requests by `model` before computing anything. Use the provided `percentile()` helper for
`latency_p50_ms` and `latency_p95_ms` — don't reimplement percentile math by hand. Make sure
`quality_ok_rate` is computed *within* each model's own requests, not across the whole batch — a
90% quality rate on one model and a 50% quality rate on another should never collapse into one
in-between number.

### Task 4 — Implement `compute_error_budget`

Compute the error budget for `"availability"` and `"quality"` using the exact same formula,
applied to two different failure definitions — `success: false` for availability, `quality_ok:
false` for quality. `allowed_failures = total_requests * (1 - target)` can come out to `0` or
close to it at small sample sizes and high targets — guard the division so a target of `1.0` (or
just a small sample) doesn't crash the script.

### Task 5 — Run it and confirm your output matches the reference

```
python instrument_ai_service.py service_request_log.json slo_config.json
```

You should see: **100% availability** (target 99%, 0% of the availability error budget consumed —
this service looks completely healthy on the traditional signal) but **only 70% quality** (target
95%, **600%** of the quality error budget consumed) — and the per-model breakdown should show
`support-copilot` at a 90% quality rate against `rag-research-agent` at just 50%, which is what's
actually driving the blended 70% number down. Compare your printed report and the written
`observability_report.json` against
[`codebase/solutions/week-10/session-10.6/README.md`](../../../solutions/week-10/session-10.6/README.md),
which has the exact verified output.

## Debug the Reasoning

If you'd stopped this exercise after implementing `compute_golden_signals` and
`compute_error_budget` for availability only — never building the quality SLI or the per-model
breakdown — the script would still run, still print a report, and still look "done." It would also
report a service that's in perfect health: 100% availability, comfortably inside budget, nothing
to see. Using this session's "done well vs. done technically" framing: what's actually missing
from that version, and why would a platform team relying on it get blindsided by exactly the
problem this dataset is built to demonstrate?

*Hint:* think about what `quality_ok` is actually standing in for — a response that returns
successfully (no exception, no timeout, no HTTP error) but is wrong, unsupported, or hallucinated
is not the same claim as a response that's actually correct. Which signal would ever catch that
difference?

## What "done" looks like

- All three TODO functions are implemented — no `NotImplementedError` left anywhere.
- Running the script against the provided files produces the exact numbers above: 100%
  availability (0% budget consumed) and 70% quality (600% budget consumed), with
  `rag-research-agent` visibly worse than `support-copilot` in the per-model breakdown.
- You can explain, in your own words, why `latency_failed_avg_ms` returning `None` (instead of `0`
  or crashing) is the correct behavior when a dataset happens to have zero failed requests.
- You can explain why the error-budget math is computed identically for both SLIs, and what it
  would mean — practically, for an on-call engineer — to only ever compute it for availability.

## Checking your work

Compare your filled-in file against the worked reference in
[`codebase/solutions/week-10/session-10.6/`](../../../solutions/week-10/session-10.6/), which
includes the fully implemented `instrument_ai_service.py` plus a README documenting real, verified
output.

## Pro path

Extend `instrument_ai_service.py` with one additional, genuinely useful signal of your own design —
for instance, a per-model cost-per-request average (useful for comparing whether a more expensive
model is actually earning its cost in quality), or a rolling window that recomputes the error
budget over just the most recent N requests instead of the whole batch, so a recent regression
isn't diluted by a longer healthy history. Then write a short paragraph, from an on-call SRE's
seat, on whether you'd page a human immediately for this dataset's quality-budget breach, or let it
wait for the next business-hours review — the same required-vs-advisory line Sessions 1.6 through
9.6 have each raised, now applied to a quality SLI specifically.
