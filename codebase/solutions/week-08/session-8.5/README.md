# Solution: Canary Ramp-Up Decider

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `check_sample_size(step, thresholds)` | `None` (adequate) or a reason string (too small) | Compares `step["sample_size"]` against `thresholds["min_sample_size"]`. Nothing else about the step matters here — this check exists purely to decide whether the other metrics are trustworthy yet. |
| `check_quality_metrics(step, baseline, thresholds)` | A list of reason strings for every breached metric | Two independent checks: `eval_score` must clear `eval_score_floor`; `negative_feedback_rate` minus the baseline's own rate must not exceed `max_negative_feedback_rate_delta`. Either, both, or neither can fail. |
| `decide_step(step, baseline, thresholds)` | `(decision, reasons)` | Sample size is checked first — an inadequate sample is an automatic `HOLD`, and the quality metrics are never even consulted, because acting on them (in either direction) would be acting on noise. Only once the sample is adequate does a quality breach become `ROLLBACK`; clearing both checks is `PROMOTE`. |

## Sample input / output

Given this repo's `canary_metrics.json` — a `chat-model-v7` canary with a
baseline eval score of 0.91 and a 4.0% baseline negative-feedback rate,
walking three real moments in its ramp:

```
$ python ramp_decider.py canary_metrics.json
Canary Ramp-Up Decision Report
===============================
Model version: chat-model-v7
Baseline eval score: 0.91   Baseline negative-feedback rate: 4.0%
Thresholds: min sample size 500, eval score floor 0.85, max negative-feedback delta 2.0%

Step 1 -- 5% traffic
  Sample size: 650 (min required: 500)
  Eval score: 0.90 (floor: 0.85)
  Negative feedback rate: 4.5% (baseline 4.0%, max delta +2.0%)
  Decision: PROMOTE
  Reasons: sample size adequate; eval score and feedback rate within thresholds -- advance to next traffic step.

Step 2 -- 25% traffic
  Sample size: 42 (min required: 500)
  Eval score: 0.83 (floor: 0.85)
  Negative feedback rate: 7.0% (baseline 4.0%, max delta +2.0%)
  Decision: HOLD
  Reasons:
    - sample size 42 is below the minimum 500 needed to trust this step's metrics yet -- hold at current traffic until more data arrives

Step 3 -- 25% traffic
  Sample size: 5300 (min required: 500)
  Eval score: 0.79 (floor: 0.85)
  Negative feedback rate: 9.5% (baseline 4.0%, max delta +2.0%)
  Decision: ROLLBACK
  Reasons:
    - eval score 0.79 is below the floor of 0.85
    - negative feedback rate 9.5% exceeds baseline 4.0% by more than the allowed 2.0% delta

Ramp halted: a ROLLBACK step means later steps in this file (if any) never actually happened -- they're historical/what-if data only.
```

## Why each decision comes out the way it does

- **Step 1, 5% traffic — `PROMOTE`.** 650 requests clears the 500-request
  minimum, the eval score (0.90) clears the 0.85 floor, and the
  negative-feedback rate (4.5%) is only 0.5 percentage points above the
  4.0% baseline — well inside the allowed 2.0-point delta. Every check
  passes, so the ramp advances.
- **Step 2, 25% traffic — `HOLD`, despite bad-looking numbers.** By eye,
  0.83 eval score and 7.0% negative feedback both look like a regression —
  they're on the wrong side of both thresholds. But only 42 requests have
  landed on this step so far, nowhere near the 500-request minimum, so
  `check_sample_size` fires before `check_quality_metrics` is even called.
  This is the exercise's central point: reacting to 42 requests — promoting
  because they happen to look fine, or rolling back because a handful look
  bad — is deciding on noise, not signal.
- **Step 3, 25% traffic (re-checked later) — `ROLLBACK`.** Same traffic
  percentage, same-shaped bad numbers, but now 5,300 requests have
  accumulated — comfortably past the sample-size floor. The regression that
  looked merely suggestive at 42 requests is now a real, actionable signal:
  eval score is still below the floor, and negative feedback is still
  running well above the allowed delta from baseline. This time the sample
  size check passes, so the quality breach is what actually decides the
  outcome — `ROLLBACK`.

Notice `check_sample_size` runs *before* `check_quality_metrics` in
`decide_step` — sample size gates whether the quality numbers are even
consulted, not just which decision wins when both fire. A regression that's
statistically real doesn't become real faster by skipping this order; it
just means false-positive rollbacks (and false-confidence promotions) on
tiny samples are structurally impossible in this decider, by construction.

## Verifying this script and its data

```
python -m py_compile ramp_decider.py
python ramp_decider.py canary_metrics.json
```

Both commands were run against this solution to produce the output above
verbatim.
