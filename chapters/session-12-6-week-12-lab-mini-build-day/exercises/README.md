# Exercise: `llmops_pipeline.py` — Fine-Tune Trigger → Eval Gate → Canary → Promote, End to End

**Session 12.6 — Week 12 Lab: Mini Build Day**
**Format:** Fill in 3 TODO functions (stdlib only, no real training job, eval harness, or canary
deployment required) — ~45–60 minutes
**Files provided here:** `llmops_pipeline.py`, `finetune_run.json`, `eval_results.json`,
`canary_metrics.json`, `promotion_policy.json`

---

## Why this exercise

Every prior session this week built one piece of the model lifecycle in isolation: a real model
registry with lineage instead of a guess about what's currently running (12.1); RAG and agent
infrastructure — index freshness, tool-call bounding — as an operational surface distinct from the
model itself (12.2); a fine-tuning pipeline with a real eval gate and rollback plan, where an
aggregate metric can hide a critical regression (12.3); evaluation as first-class infrastructure,
where the eval suite itself can go stale or have blind spots (12.4); and model retirement, where
"retired on paper" and "actually decommissioned" are different claims (12.5). Today's build is the
synthesis — one small tool that takes a candidate fine-tune run through a real eval gate, a real
canary gate, and a final promotion decision, refusing to promote on a shortcut the same way Session
11.6 refused to let unattributed cost or a blended team total slide by.

There's no `project/` folder for this session — this tool *is* the week's capstone, in the same
spirit as Session 11.6's `cost_attribution_dashboard.py` one week ago.

## What you're building

`llmops_pipeline.py` reads four JSON files and produces a full pipeline report:

- **`finetune_run.json`** — metadata about the candidate fine-tune run: `run_id`, `base_model`,
  `dataset_version`, `candidate_model_id`, `champion_model_id`, `trained_at` — the real registry
  entry with real lineage Session 12.1 argued a promotion needs, not a guess about what's running.
- **`eval_results.json`** — candidate vs. champion scores across five named suites, each with an
  `is_critical` flag. Self-contained for this session — you don't need to have done 12.3's exercise
  to work through this one, though the underlying "an aggregate can hide a critical regression"
  argument is the same one 12.3 built.
- **`canary_metrics.json`** — per-segment metrics (by region) for the candidate after it clears the
  eval gate: `request_count`, `error_rate_pct`, `latency_p99_ms`, `cost_per_request_usd`, plus each
  segment's `champion_baseline` for comparison.
- **`promotion_policy.json`** — eval-gate regression tolerances (critical vs. non-critical), canary
  aggregate thresholds AND per-segment thresholds (both have to be checked — this is the crux of the
  exercise), and a minimum canary duration/sample size before a decision is even allowed.

Your job is to fill in three functions:

1. **`evaluate_eval_gate(eval_results, promotion_policy)`** — checks every eval suite against its
   regression tolerance and returns `PASS` or `BLOCK`. A critical-suite regression beyond tolerance
   blocks regardless of how healthy any other suite (or an aggregate) looks — 12.3's central point,
   made concrete.
2. **`evaluate_canary_gate(canary_metrics, promotion_policy)`** — checks BOTH the blended,
   request-count-weighted aggregate AND every individual segment against policy thresholds. This is
   the whole point of the exercise: an aggregate that looks healthy is not sufficient evidence to
   promote if one segment is quietly breaching a real threshold.
3. **`decide_promotion(eval_gate_result, canary_gate_result, finetune_run)`** — combines both gate
   results into a final `PROMOTE` / `HOLD` / `ROLLBACK` decision with a full reasoning trail naming
   the specific blocking suite(s) or breaching segment(s), never just "a gate failed."

Full docstrings for each TODO, including exact expected field names and edge cases (a canary that
hasn't run long enough yet, a comfortably-passing aggregate alongside a breaching segment), are in
the starter file itself — read them closely before writing any code.

## The tasks

### Task 1 — Read all four input files before writing any code

Open `finetune_run.json`, `eval_results.json`, `canary_metrics.json`, and `promotion_policy.json`
side by side. Which eval suites are marked `is_critical`? Does either critical suite's candidate
score fall below its champion score, and by how much compared to `promotion_policy.json`'s critical
tolerance? Look at `canary_metrics.json`'s four segments — does one region's `latency_p99_ms` stand
out from the other three? Know what the data actually says before writing a check against it — the
punchline of this exercise only lands if you've noticed the pattern in the raw data first.

### Task 2 — Implement `evaluate_eval_gate`

For every suite, compute `regression_pct = (champion_score - candidate_score) * 100` — a positive
number means the candidate is worse. Compare it against the CRITICAL tolerance if `is_critical` is
`True`, else the non-critical tolerance. The gate's verdict is `BLOCK` if *any* suite breaches its
tolerance, `PASS` otherwise. Notice this function never computes a single blended "overall accuracy"
number at all — that's deliberate; an aggregate is exactly the kind of number that can hide a
critical-suite regression underneath a healthy-looking average.

### Task 3 — Implement `evaluate_canary_gate`

First, gate on data sufficiency: if the canary hasn't run long enough or hasn't seen enough total
requests yet (checked against `promotion_policy.json["canary_gate"]`'s minimums), return
`"verdict": "INSUFFICIENT_DATA"` immediately — there isn't enough evidence yet to decide either way.
Otherwise, compute the request-count-weighted blended aggregate across all segments for error rate,
latency, and cost, and check it against `aggregate_thresholds`. Then — the step that's easy to
skip — check *every individual segment* against the separate, tighter `segment_thresholds`. The
gate's verdict is `BLOCK` if the aggregate breaches anything, OR if any single segment does, even if
the aggregate is comfortably within tolerance.

### Task 4 — Implement `decide_promotion`

Combine both gate results in this order: an eval-gate `BLOCK` means `HOLD` (the candidate never
reaches canary traffic at all); an `INSUFFICIENT_DATA` canary gate also means `HOLD` (not enough
evidence yet); a canary-gate `BLOCK` means `ROLLBACK` (the candidate is already receiving live
traffic, so a breach means pulling it back, not just declining to promote it); both gates `PASS`
means `PROMOTE`. Every non-`PROMOTE` decision needs a `reasoning_trail` naming the *specific*
blocking suite(s) or breaching segment(s) responsible.

### Task 5 — Run it and confirm your output matches the reference

```
python llmops_pipeline.py finetune_run.json eval_results.json canary_metrics.json promotion_policy.json
```

You should see: **eval gate `PASS`** (no suite breaches its tolerance — `customer_policy_compliance`
regresses `0.70pp` against a `1.0pp` critical tolerance, close but within it), then **canary gate
`BLOCK`** — the blended aggregate looks healthy on every metric (`latency_p99=907.1ms` against a
`950ms` aggregate ceiling), but the **`eu-enterprise`** segment alone is at `latency_p99=1250.0ms`
against a **`900ms`** segment ceiling — `350ms` over, entirely on its own, invisible in the
aggregate. Final decision: **`ROLLBACK`**. Compare your printed report and the written
`llmops_pipeline_report.json` against
[`codebase/solutions/week-12/session-12.6/README.md`](../../../codebase/solutions/week-12/session-12.6/README.md),
which has the exact verified output.

## Debug the Reasoning

If you'd implemented `evaluate_canary_gate` to check *only* the blended aggregate — reasoning "if the
overall numbers are healthy, the candidate is healthy" — the script would still run, still print a
report, and the aggregate alone would say everything is fine: `error_rate=0.44%` (well under `1.0%`),
`latency_p99=907.1ms` (under the `950ms` ceiling), `cost/req=$0.0185` (under `$0.021`). It would
promote a candidate that's actively serving `eu-enterprise` traffic at `350ms` over policy on every
single request in that segment. Using this session's "done well vs. done technically" framing: what's
actually missing from that version, and why would a platform team relying on it get blindsided the
moment `eu-enterprise` customers start complaining?

*Hint:* think about what a request-count-weighted average actually does to a small segment's extreme
values when it's blended in with three much larger, healthier segments. Does a weighted average ever
let one segment's number "win" on its own, no matter how bad it is?

## GenAI Prompting Practice

<details>
<summary>Show a strong reference prompt for this build</summary>

```
Write a Python CLI tool, llmops_pipeline.py, that runs a candidate
fine-tune through an eval gate, a canary gate, and a final promotion
decision. It reads four JSON files:

1. finetune_run.json -- {run_id, base_model, dataset_version,
   candidate_model_id, champion_model_id, trained_at}

2. eval_results.json -- {run_id, candidate_model_id, champion_model_id,
   evaluated_at, suites: [{suite_name, is_critical, sample_size,
   candidate_score, champion_score}, ...]}

3. canary_metrics.json -- {run_id, candidate_model_id, champion_model_id,
   canary_started_at, canary_duration_hours, segments: [{segment,
   request_count, error_rate_pct, latency_p99_ms, cost_per_request_usd,
   champion_baseline}, ...]}

4. promotion_policy.json -- {eval_gate: {critical_suite_regression_tolerance_pct,
   non_critical_suite_regression_tolerance_pct}, canary_gate:
   {min_canary_duration_hours, min_total_requests, aggregate_thresholds:
   {max_error_rate_pct, max_latency_p99_ms, max_cost_per_request_usd},
   segment_thresholds: {same three keys}}}

Implement THREE functions:

- evaluate_eval_gate(eval_results, promotion_policy) -> checks EVERY
  suite's regression (champion_score - candidate_score, as percentage
  points) against its applicable tolerance (critical vs non-critical).
  Verdict is BLOCK if ANY suite breaches -- never compute a single
  blended "overall" score, since that's exactly what can hide a critical
  regression.

- evaluate_canary_gate(canary_metrics, promotion_policy) -> first checks
  whether the canary has run long enough / seen enough total requests
  (return INSUFFICIENT_DATA if not). Otherwise computes a
  request-count-weighted blended aggregate across segments AND checks
  every individual segment separately against segment_thresholds --
  flag any segment breach even if the aggregate is fine.

- decide_promotion(eval_gate_result, canary_gate_result, finetune_run) ->
  HOLD if eval gate blocked or canary has insufficient data; ROLLBACK if
  eval passed but canary gate blocked (candidate is already live);
  PROMOTE if both gates pass. Include a reasoning_trail naming the
  specific blocking suite(s) or breaching segment(s).

Then write the full computed report to llmops_pipeline_report.json
(never just print it), and print a clear report showing the eval gate
verdict per suite, the canary gate's aggregate AND per-segment results,
and the final promotion decision with its reasoning.
```

</details>

## Checking your work

Compare your filled-in file against the worked reference in
[`codebase/solutions/week-12/session-12.6/`](../../../codebase/solutions/week-12/session-12.6/), which
includes the fully implemented `llmops_pipeline.py` plus a README documenting real, verified output.

## Pro path

Extend `llmops_pipeline.py` with one additional, genuinely useful signal of your own design — for
instance, a per-segment cost-delta-from-champion-baseline check (using each segment's own
`champion_baseline`, rather than a fixed policy threshold, to catch a *relative* regression even when
the absolute number is still under the policy ceiling), or a "near-miss" flag on any suite or segment
that passed its gate but used more than, say, 80% of its available tolerance — a genuinely useful
early-warning signal distinct from an outright breach. Then write a short paragraph, from an on-call
LLMOps reviewer's seat, on whether `eu-enterprise`'s breach should trigger an automatic rollback with
no human in the loop, or a page for a human decision — the same required-vs-advisory line Sessions 1.6
through 11.6 have each raised, now applied to a live canary rollout.
