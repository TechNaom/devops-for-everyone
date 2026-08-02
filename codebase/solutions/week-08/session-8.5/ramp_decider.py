#!/usr/bin/env python3
"""
Canary Ramp-Up Decider -- Session 8.5, Progressive Delivery for Models --
reference solution.

Takes `canary_metrics.json` (model version, baseline metrics, thresholds,
and a list of ramp steps) and decides, for EACH step, PROMOTE, HOLD, or
ROLLBACK -- with a clear reason.

Run it:

    python ramp_decider.py canary_metrics.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_sample_size(step, thresholds):
    sample_size = step["sample_size"]
    min_sample_size = thresholds["min_sample_size"]
    if sample_size < min_sample_size:
        return (f"sample size {sample_size} is below the minimum {min_sample_size} "
                f"needed to trust this step's metrics yet -- hold at current traffic "
                f"until more data arrives")
    return None


def check_quality_metrics(step, baseline, thresholds):
    reasons = []

    eval_score = step["eval_score"]
    floor = thresholds["eval_score_floor"]
    if eval_score < floor:
        reasons.append(f"eval score {eval_score} is below the floor of {floor}")

    rate = step["negative_feedback_rate"]
    base_rate = baseline["negative_feedback_rate"]
    max_delta = thresholds["max_negative_feedback_rate_delta"]
    if (rate - base_rate) > max_delta:
        reasons.append(
            f"negative feedback rate {rate:.1%} exceeds baseline {base_rate:.1%} "
            f"by more than the allowed {max_delta:.1%} delta"
        )

    return reasons


def decide_step(step, baseline, thresholds):
    sample_reason = check_sample_size(step, thresholds)
    if sample_reason:
        return "HOLD", [sample_reason]

    quality_reasons = check_quality_metrics(step, baseline, thresholds)
    if quality_reasons:
        return "ROLLBACK", quality_reasons

    return "PROMOTE", []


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
