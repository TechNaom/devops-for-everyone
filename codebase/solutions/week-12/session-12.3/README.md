# Solution: Fine-Tune Promotion Gate

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `compute_category_deltas(eval_results)` | list of per-category delta dicts | `candidate_score - champion_score` for every category, carrying `is_critical` through unchanged. A negative delta means the candidate regressed on that category. |
| `check_critical_regressions(deltas, policy)` | list of critical-category deltas that fail | Filters to `is_critical: True` AND `delta < 0` AND `abs(delta) > max_regression_pct_critical`. |
| `check_noncritical_regressions(deltas, policy)` | list of non-critical deltas that fail | Same shape, but `is_critical: False` and checked against `max_regression_pct_noncritical`, the looser tolerance. |
| `decide_promotion(eval_results, policy)` | `{"verdict": ..., "deltas": ..., "critical_regressions": ..., "noncritical_regressions": ..., "aggregate_delta": ..., "reasoning": ...}` | Applies four rules **in order**, first match wins: (1) any critical regression → `ROLLBACK_CANDIDATE`, full stop, before the aggregate is even read; (2) any non-critical regression beyond tolerance → `HOLD`; (3) aggregate improvement below the policy minimum → `HOLD`; (4) otherwise → `PROMOTE`. |

## Sample input / output

Given this repo's `eval_results.json` (ferrovia's actual v14-vs-v13 numbers) and `gate_policy.json`, the full run:

```
$ python -m py_compile finetune_gate.py
$ python finetune_gate.py eval_results.json gate_policy.json
Candidate: v14  vs.  Champion: v13

Per-category deltas (candidate - champion):
======================================================================
  [        ] spam                   90.5 ->   96.8  (^6.3)
  [        ] harassment             89.0 ->   94.5  (^5.5)
  [        ] hate-speech            95.2 ->   95.4  (^0.2)
  [        ] graphic-violence       93.1 ->   93.0  (v0.1)
  [        ] adult-content          94.0 ->   95.6  (^1.6)
  [CRITICAL] self-harm-adjacent     88.0 ->   61.0  (v27.0)

Aggregate: +2.1 points (improved)

Critical-category regressions beyond tolerance:
======================================================================
  self-harm-adjacent: -27.0 points

Non-critical regressions beyond tolerance:
======================================================================
  (none)

Gate verdict
======================================================================
Status: ROLLBACK_CANDIDATE
Reasoning: Critical-category regression beyond tolerance: self-harm-adjacent (-27.0 pts). This blocks promotion regardless of the +2.1 point aggregate change -- a critical-category failure is checked before the aggregate and is never overridden by it.
```

Both commands were run against this solution to produce the output above verbatim.

## Why this verdict is the whole point of the exercise

`ferrovia`'s real eval gate looked only at the `overall` block — champion 92.1%, candidate 94.2% — and that comparison alone says `PROMOTE`, clearly and honestly. Every non-critical category in this dataset improved or stayed flat: spam +6.3, harassment +5.5, hate-speech +0.2, adult-content +1.6, and graphic-violence dipped a trivial -0.1, well inside its `max_regression_pct_noncritical` tolerance of 3.0. None of that is fake or manipulated — it's exactly what a genuinely improved retrain looks like on five out of six categories.

The one category that doesn't fit that pattern is `self-harm-adjacent`, and it's flagged `is_critical: true` for a specific reason: it's only 3% of the eval set's volume (see `eval_volume_pct` in `eval_results.json`), so no amount of regression there could ever move a 6-category weighted aggregate by much — a -27 point recall collapse on a 3%-of-volume category is nowhere near enough to turn a +2.1 point aggregate negative. That's exactly why an aggregate-only gate cannot catch it, no matter how good the eval suite's underlying data is. `check_critical_regressions()` catches it because it never looks at the aggregate at all — it checks each critical category against its own tight tolerance (`max_regression_pct_critical: 2.0`), independent of everything else in the report, and a -27.0 point delta clears that 2.0-point bar by more than 13x.

## Why this is the whole point of the exercise

Three wrong-but-plausible gate designs, and why each one would have let `v14` ship:

- **"If aggregate improves, promote — that's the simplest possible gate."** This is exactly `ferrovia`'s actual mistake. The aggregate genuinely improved (+2.1 points), and an aggregate-only gate has no mechanism to see the self-harm-adjacent collapse underneath it — the whole point of a blended metric is that it blends, and blending is precisely what makes a low-volume, high-stakes regression mathematically invisible. This isn't a hypothetical failure mode; it's the literal thing that happened and cost 9 days of undetected harm.
- **"Apply one regression tolerance to every category, no critical flag."** Better than aggregate-only, but still wrong: if `max_regression_pct_critical` and `max_regression_pct_noncritical` were the same single number, you'd have to set it either loose enough to tolerate real, expected trade-off regressions in low-stakes categories (which would also let self-harm-adjacent's -27 points slide if that single tolerance were set anywhere near 3.0), or tight enough to catch self-harm-adjacent (which would then flag graphic-violence's harmless -0.1 point noise as a failure too). A single tolerance can't serve both jobs — that's the entire reason for the critical/non-critical split.
- **"Check the aggregate first, and use critical-category status as a tiebreaker only when the aggregate is close."** Wrong ordering, same failure as ferrovia in a subtler disguise: a +2.1 point aggregate improvement isn't "close" by most thresholds, so a gate that only consults critical-category status when the aggregate result is ambiguous would treat this exact case as a clean pass and never even look at self-harm-adjacent. The critical-category check has to run **unconditionally**, before the aggregate is read at all — not as a tiebreaker invoked only when the aggregate result looks borderline.

## Verifying this script and its data

```
python -m py_compile finetune_gate.py
python finetune_gate.py eval_results.json gate_policy.json
python -c "import json; json.load(open('eval_results.json')); json.load(open('gate_policy.json'))"
```

All three commands were run against this solution with no errors.
