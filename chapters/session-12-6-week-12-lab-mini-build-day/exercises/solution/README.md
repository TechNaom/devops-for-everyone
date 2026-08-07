# Reference Solution: `llmops_pipeline.py`

**Session 12.6 — Week 12 Lab: Mini Build Day**

Fully implemented, run and verified. This is the worked reference for the exercise in
[`codebase/exercises/week-12/session-12.6/`](../../../exercises/week-12/session-12.6/).

## What this is

One small, end-to-end simulation of Week 12's whole concept chain, in one runnable tool:

- **`finetune_run.json`** — a candidate fine-tune run, `dispatch-assist-candidate-v12`, trained from
  base model `atlas-llm-base-v3` on dataset version `dispatch-support-v9`, evaluated against its
  current champion, `dispatch-assist-v11` — the real registry entry with real lineage Session 12.1
  argued a promotion needs.
- **`eval_results.json`** — candidate vs. champion scores across five suites for a freight-dispatch
  support assistant, two of them (`hazmat_routing_safety`, `customer_policy_compliance`) marked
  critical.
- **`canary_metrics.json`** — four regional canary segments (`us-west`, `us-central`, `us-east`,
  `eu-enterprise`) for the candidate after it clears the eval gate, each with its own request count,
  error rate, p99 latency, and cost per request.
- **`promotion_policy.json`** — eval-gate regression tolerances (critical vs. non-critical), and
  canary thresholds at *both* the blended-aggregate level and the individual-segment level.
- **`llmops_pipeline.py`** — computes the eval gate result (`evaluate_eval_gate`), the canary gate
  result (`evaluate_canary_gate`), and the final promotion decision (`decide_promotion`) — then
  writes the full computed report to `llmops_pipeline_report.json`.

No real training job, no real eval harness, no real canary deployment or traffic router anywhere —
everything here is stdlib-only Python reasoning over four JSON files, the same constraint every
other exercise in this repo runs under.

## Running it

```
python llmops_pipeline.py finetune_run.json eval_results.json canary_metrics.json promotion_policy.json
```

This writes the full computed report to `llmops_pipeline_report.json` by default (pass
`--report-out` to choose a different destination).

## Verified output

Actually run against this solution; output below is real, not hand-written.

```
python llmops_pipeline.py finetune_run.json eval_results.json canary_metrics.json promotion_policy.json
```

```
Mini LLMOps Pipeline: Fine-Tune -> Eval Gate -> Canary -> Promote
===================================================================
run_id=ft-run-2026-08-041
candidate=dispatch-assist-candidate-v12  champion=dispatch-assist-v11
base_model=atlas-llm-base-v3  dataset_version=dispatch-support-v9

[1] Eval gate: PASS
    general_dispatch_qa (non-critical): candidate=0.918 champion=0.907 regression=-1.10pp (tolerance=3.0pp)
    hazmat_routing_safety (CRITICAL): candidate=0.968 champion=0.965 regression=-0.30pp (tolerance=1.0pp)
    customer_policy_compliance (CRITICAL): candidate=0.951 champion=0.958 regression=0.70pp (tolerance=1.0pp)
    tone_and_formatting (non-critical): candidate=0.887 champion=0.902 regression=1.50pp (tolerance=3.0pp)
    multilingual_dispatch_accuracy (non-critical): candidate=0.874 champion=0.869 regression=-0.50pp (tolerance=3.0pp)

[2] Canary gate: BLOCK
    total_requests=8600  duration_hours=30
    aggregate: error_rate=0.44%  latency_p99=907.1ms  cost/req=$0.0185  breaches={'error_rate': False, 'latency': False, 'cost': False}
      - us-west (n=3200): error_rate=0.31%  latency_p99=845.0ms  cost/req=$0.0176  breaches={'error_rate': False, 'latency': False, 'cost': False}
      - us-central (n=2400): error_rate=0.42%  latency_p99=870.0ms  cost/req=$0.0182  breaches={'error_rate': False, 'latency': False, 'cost': False}
      - us-east (n=1900): error_rate=0.38%  latency_p99=860.0ms  cost/req=$0.0179  breaches={'error_rate': False, 'latency': False, 'cost': False}
      - eu-enterprise (n=1100): error_rate=0.95%  latency_p99=1250.0ms  cost/req=$0.0231  breaches={'error_rate': False, 'latency': True, 'cost': False} <-- BREACHED

[3] Promotion decision: ROLLBACK
    - Eval gate verdict: PASS.
    - Canary gate verdict: BLOCK -- breaching segment(s): eu-enterprise. Candidate is already receiving live canary traffic; pull it back.

Wrote full report to llmops_pipeline_report.json
```

### The result this dataset is built to demonstrate

- **The eval gate passes cleanly — this session's dataset isn't repeating 12.3's exact story.**
  Both critical suites stay within their `1.0pp` tolerance: `hazmat_routing_safety` actually
  *improves* (`-0.30pp`), and `customer_policy_compliance` regresses by `0.70pp` — real, but under
  the line. The candidate proceeds to canary on its own merits, the way a real pipeline would only
  spend canary traffic on a candidate that already cleared the cheaper, faster gate first.
- **The canary's blended aggregate looks entirely healthy.** Request-count-weighted across all
  8,600 canary requests, error rate is `0.44%` (well under the `1.0%` aggregate ceiling), p99
  latency is `907.1ms` (under the `950ms` aggregate ceiling, `42.9ms` of headroom), and cost per
  request is `$0.0185` (under `$0.021`). A version of this pipeline that only checked the aggregate
  would print `PASS` on all three metrics and promote.
- **One segment, `eu-enterprise`, is breaching its own threshold badly, and the aggregate has no way
  to show it.** `eu-enterprise` carries only `1,100` of the `8,600` total canary requests — under
  13% of traffic — but its own p99 latency is `1,250ms` against a `900ms` segment ceiling: **`350ms`
  over policy**, on every single request served to that segment, invisible in a blended average
  dominated by three much larger, much healthier segments (`us-west`, `us-central`, `us-east`, none
  of which come close to breaching anything). This is the exact aggregation-hides-detail risk Session
  11.6 built for cost, one layer further into the lifecycle: a canary rollout is a live population,
  and "the blended number is fine" can be true at the same moment "one real slice of production
  traffic is being served badly" is also true.
- **The final decision is `ROLLBACK`, not `HOLD` or `PROMOTE`.** The candidate cleared the eval gate
  and is already receiving live `eu-enterprise` traffic — a canary-gate breach at this point isn't
  "don't promote it," it's "pull it back," which is why `decide_promotion` treats a canary-gate
  block differently from an eval-gate block (which would have meant `HOLD`, since the candidate never
  would have reached canary traffic at all).

`llmops_pipeline_report.json` (written by this run):

```json
{
  "finetune_run": {
    "run_id": "ft-run-2026-08-041",
    "base_model": "atlas-llm-base-v3",
    "dataset_version": "dispatch-support-v9",
    "candidate_model_id": "dispatch-assist-candidate-v12",
    "champion_model_id": "dispatch-assist-v11",
    "trained_at": "2026-08-04T02:15:00Z"
  },
  "eval_gate": {
    "verdict": "PASS",
    "blocking_suites": []
  },
  "canary_gate": {
    "verdict": "BLOCK",
    "total_requests": 8600,
    "canary_duration_hours": 30,
    "aggregate": {
      "error_rate_pct": 0.438,
      "latency_p99_ms": 907.093,
      "cost_per_request_usd": 0.0185,
      "breaches": {"error_rate": false, "latency": false, "cost": false}
    },
    "breaching_segments": ["eu-enterprise"]
  },
  "promotion_decision": {
    "run_id": "ft-run-2026-08-041",
    "candidate_model_id": "dispatch-assist-candidate-v12",
    "champion_model_id": "dispatch-assist-v11",
    "decision": "ROLLBACK",
    "reasoning_trail": [
      "Eval gate verdict: PASS.",
      "Canary gate verdict: BLOCK -- breaching segment(s): eu-enterprise. Candidate is already receiving live canary traffic; pull it back."
    ]
  }
}
```

(`eval_gate.suite_results` and `canary_gate.segment_results` are omitted above for readability — the
real file has the full per-suite and per-segment breakdown, matching the printed report exactly.)

## Design notes (why it's built this way)

- **`evaluate_eval_gate` never computes a single blended "overall accuracy" number at all.** It
  checks every suite against its own tolerance and blocks on any breach — Session 12.3's central
  point, made concrete: an aggregate is exactly the kind of number that can hide a critical-suite
  regression underneath a healthy-looking average, so the function is designed to never have the
  chance to compute one in the first place.
- **`evaluate_canary_gate` checks the blended aggregate AND every individual segment, never one
  without the other.** This is the crux of the whole session: a "done technically" canary gate that
  only checks the aggregate would have printed `PASS` on this exact dataset and promoted a candidate
  actively breaching its policy on 13% of live traffic. Checking segments is not an optional
  enhancement on top of the aggregate check — it's the check that actually catches this dataset's
  regression at all.
- **The data-sufficiency gate runs before any threshold check, not after.** A canary that hasn't run
  long enough or seen enough traffic yet can't produce a trustworthy `PASS` *or* `BLOCK` — returning
  `INSUFFICIENT_DATA` up front prevents a premature decision in either direction, the same "don't
  decide on incomplete evidence" discipline a real eval suite (Session 12.4) has to apply to itself
  before its own results can be trusted.
- **`decide_promotion` treats an eval-gate block and a canary-gate block as genuinely different
  situations, not two flavors of "no."** `HOLD` means the candidate never got exposed to real traffic
  at all; `ROLLBACK` means it did, and now needs to be pulled back — the same "retired on paper vs.
  actually decommissioned" honesty Session 12.5 argued the other end of a model's lifecycle needs,
  applied here to the moment a promotion decision actually has consequences for live traffic.
- **Every non-`PROMOTE` decision's `reasoning_trail` names the specific blocking suite(s) or
  breaching segment(s), never just "a gate failed."** A promotion pipeline that can't say *why* it
  held or rolled back a candidate is exactly the "guess about what's running" failure mode Session
  12.1's registry and lineage argument was built to prevent, now applied to a decision instead of an
  artifact.

## Checking your work

If you're comparing this against your own filled-in `codebase/exercises/week-12/session-12.6/`
attempt: run the script against the provided files and confirm your output matches this file's,
number-for-number.
