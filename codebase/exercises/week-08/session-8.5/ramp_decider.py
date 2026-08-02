#!/usr/bin/env python3
"""
Canary Ramp-Up Decider -- Session 8.5, Progressive Delivery for Models.

Session 8.1's release_gate.py decided whether a single artifact should ship
to a single environment. This is the natural sequel: a new model version is
already mid-rollout, moving through a canary ramp (5% -> 25% -> 100% of real
traffic), and at each step you have real metrics for that step's traffic
slice -- how many requests it actually saw, an automated eval score computed
on its outputs, and a negative-feedback rate (thumbs-down / regeneration
rate) compared to the currently-serving baseline.

Takes `canary_metrics.json` (the model version, the baseline's own eval
score and negative-feedback rate, the thresholds that define "good enough,"
and a list of ramp steps in the order they happened) and decides, for EACH
step, one of three outcomes:

    PROMOTE   -- metrics are healthy on an adequate sample; advance to the
                 next traffic percentage.
    HOLD      -- the sample size at this step is too small to trust yet;
                 stay at the current traffic percentage and wait for more
                 data before deciding anything.
    ROLLBACK  -- the sample size is adequate, and the metrics breached a
                 threshold; revert this canary immediately.

The whole point: a model can be "working" -- 200 responses, normal latency
-- while quietly getting worse. Infrastructure health metrics can't catch
that. And a small sample can't be trusted either way, whether it happens to
look good or bad -- that's the same statistical trap as a 40-request slice
"proving" a regression that's actually just noise.

Run it:

    python ramp_decider.py canary_metrics.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: check_sample_size
#
# `step` is one entry from canary_metrics.json["steps"] (has "traffic_pct",
# "sample_size", "eval_score", "negative_feedback_rate").
# `thresholds` is canary_metrics.json["thresholds"].
#
# Return None if step["sample_size"] >= thresholds["min_sample_size"].
# Return a reason STRING if the sample is too small:
#   f"sample size {n} is below the minimum {min_n} needed to trust this "
#   f"step's metrics yet -- hold at current traffic until more data arrives"
#
# Why this matters: a 2% canary slice with only 40 requests can't reliably
# tell a real regression apart from noise. Acting on it either way --
# promoting because it happened to look fine, or rolling back because 3 of
# 12 responses looked bad -- is a mistake this check exists to prevent.
# ---------------------------------------------------------------------------
def check_sample_size(step, thresholds):
    raise NotImplementedError("TODO 1: implement check_sample_size")


# ---------------------------------------------------------------------------
# TODO 2: check_quality_metrics
#
# `step` is one step dict (see above). `baseline` is
# canary_metrics.json["baseline"] (has "eval_score", "negative_feedback_rate"
# for whatever's currently serving 100% of traffic). `thresholds` is the
# thresholds dict.
#
# Return a list of reason strings -- one per breached quality metric.
# Return an empty list if both metrics are within bounds.
#
# Checks:
#   1. step["eval_score"] must be >= thresholds["eval_score_floor"].
#      If not: f"eval score {score} is below the floor of {floor}"
#   2. (step["negative_feedback_rate"] - baseline["negative_feedback_rate"])
#      must be <= thresholds["max_negative_feedback_rate_delta"].
#      If not: f"negative feedback rate {rate:.1%} exceeds baseline "
#              f"{base:.1%} by more than the allowed {max_delta:.1%} delta"
#
# This check assumes the sample is already large enough to trust -- that's
# what TODO 1 is for. Don't check sample size in here.
# ---------------------------------------------------------------------------
def check_quality_metrics(step, baseline, thresholds):
    raise NotImplementedError("TODO 2: implement check_quality_metrics")


# ---------------------------------------------------------------------------
# TODO 3: decide_step
#
# Combine the two checks above into one decision for a single step. Return
# a tuple: (decision, reasons) where decision is one of the strings
# "PROMOTE", "HOLD", "ROLLBACK", and reasons is a list of strings (empty
# list only for PROMOTE).
#
# Logic, in order:
#   1. Run check_sample_size. If it returns a reason (not None), decision is
#      "HOLD" and reasons is [that reason]. Stop here -- an inadequate
#      sample means the quality metrics below aren't trustworthy enough to
#      act on yet, in either direction.
#   2. Otherwise, run check_quality_metrics. If it returns any reasons,
#      decision is "ROLLBACK" and reasons is exactly what it returned.
#   3. Otherwise, decision is "PROMOTE" and reasons is [].
# ---------------------------------------------------------------------------
def decide_step(step, baseline, thresholds):
    raise NotImplementedError("TODO 3: implement decide_step")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) != 2:
        print("Usage: python ramp_decider.py <canary_metrics.json>")
        return 1

    data = load_json(sys.argv[1])
    baseline = data["baseline"]
    thresholds = data["thresholds"]

    print("Canary Ramp-Up Decision Report")
    print("===============================")
    print(f"Model version: {data.get('model_version', 'unknown')}")
    print(f"Baseline eval score: {baseline['eval_score']:.2f}   "
          f"Baseline negative-feedback rate: {baseline['negative_feedback_rate']:.1%}")
    print(f"Thresholds: min sample size {thresholds['min_sample_size']}, "
          f"eval score floor {thresholds['eval_score_floor']:.2f}, "
          f"max negative-feedback delta {thresholds['max_negative_feedback_rate_delta']:.1%}")
    print()

    halted = False
    for i, step in enumerate(data["steps"], start=1):
        decision, reasons = decide_step(step, baseline, thresholds)

        print(f"Step {i} -- {step['traffic_pct']}% traffic"
              + ("  (ramp already halted -- shown for the record)" if halted else ""))
        print(f"  Sample size: {step['sample_size']} (min required: {thresholds['min_sample_size']})")
        print(f"  Eval score: {step['eval_score']:.2f} (floor: {thresholds['eval_score_floor']:.2f})")
        print(f"  Negative feedback rate: {step['negative_feedback_rate']:.1%} "
              f"(baseline {baseline['negative_feedback_rate']:.1%}, "
              f"max delta +{thresholds['max_negative_feedback_rate_delta']:.1%})")
        print(f"  Decision: {decision}")
        if reasons:
            print("  Reasons:")
            for reason in reasons:
                print(f"    - {reason}")
        else:
            print("  Reasons: sample size adequate; eval score and feedback rate within thresholds -- advance to next traffic step.")
        print()

        if decision == "ROLLBACK" and not halted:
            halted = True

    if halted:
        print("Ramp halted: a ROLLBACK step means later steps in this file (if any) never actually happened -- they're historical/what-if data only.")
    else:
        print("Ramp still in progress (or completed) -- no ROLLBACK triggered across the steps evaluated.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
