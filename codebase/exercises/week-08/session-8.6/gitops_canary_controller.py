#!/usr/bin/env python3
"""
GitOps Canary Controller -- Session 8.6, Week 8 Lab: Mini Build Day.

This is the week's synthesis build: one small tool that reconciles a
GitOps-declared canary rollout the same way ArgoCD/Flux would (8.3, 8.4),
using a release-gate-shaped decision (8.1), a canary deployment strategy
(8.2), and the sample-size-before-trusting-a-signal + promote/hold/rollback
judgment Session 8.5 built for model rollouts -- applied here to any small
service running two versions side by side.

Takes:
  - `desired_state.json`  -- the DECLARED state, as Git says it should be:
    which version is stable, which version is the canary, and what percent
    of traffic the canary should be receiving right now.
  - `observed_metrics.json` -- simulated OBSERVED reality for the canary's
    traffic slice: how many requests it actually saw, its error rate, and
    an eval-score-equivalent quality signal, plus the baseline (stable
    version's) numbers and the thresholds that define "good enough."

Decides exactly one of four reconciliation actions:

    ADVANCE   -- metrics are healthy on an adequate sample; move the canary
                 to the next traffic percentage in its ramp.
    HOLD      -- the sample size is too small to trust either way; leave
                 the canary at its current traffic percentage and wait.
    ROLLBACK  -- the sample is adequate, and a threshold was breached;
                 revert all traffic to the stable version immediately.
    PROMOTE   -- metrics are healthy at the ramp's final step; the canary
                 becomes the new stable version at 100% of traffic.

...and writes an UPDATED desired_state.json-shaped file reflecting that
decision -- because in a real GitOps setup, the reconciliation decision
IS the next commit to the desired-state file, not a side log entry. The
desired-state file is the source of truth; this script's job is to
propose its next version, not just print a verdict.

Run it:

    python gitops_canary_controller.py desired_state.json observed_metrics.json
    python gitops_canary_controller.py desired_state.json observed_metrics.json --out next_state.json
"""

import argparse
import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: evaluate_health_signal
#
# `observed_metrics` is the full loaded observed_metrics.json dict. It has
# three keys you need: "observed" (has "sample_size", "error_rate",
# "eval_score"), "baseline" (the stable version's own "error_rate" and
# "eval_score", for reference in your reason strings), and "thresholds"
# (has "min_sample_size", "max_error_rate", "min_eval_score").
#
# Return a tuple: (trusted, healthy, reasons)
#   - trusted: bool -- True if observed["sample_size"] >=
#     thresholds["min_sample_size"], else False.
#   - healthy: bool -- only meaningful when trusted is True. True if BOTH
#     observed["error_rate"] <= thresholds["max_error_rate"] AND
#     observed["eval_score"] >= thresholds["min_eval_score"]. When trusted
#     is False, healthy should be False too (it's simply not evaluated).
#   - reasons: list[str] explaining the verdict:
#       * if not trusted, a single reason string:
#         f"sample size {sample_size} is below the minimum {min_sample_size} "
#         f"needed to trust this slice's metrics yet -- neither a promote "
#         f"nor a rollback should be based on this few observations"
#       * if trusted and NOT healthy, one reason string PER breached
#         threshold (there can be one or two):
#         f"error rate {error_rate:.1%} exceeds the allowed ceiling of "
#         f"{max_error_rate:.1%} (baseline is {baseline_error_rate:.1%})"
#         f"eval score {eval_score:.2f} is below the floor of "
#         f"{min_eval_score:.2f} (baseline is {baseline_eval_score:.2f})"
#       * if trusted and healthy, a single summary reason string:
#         f"sample size {sample_size} is adequate; error rate "
#         f"{error_rate:.1%} and eval score {eval_score:.2f} are both "
#         f"within threshold"
#
# ORDER MATTERS: check sample size FIRST and return immediately if it's
# too small. This is Session 8.5's core judgment call, applied to a
# generic service -- a small sample can't prove a canary is healthy any
# more reliably than it can prove one is broken. Don't check error_rate
# or eval_score at all until you know the sample is trustworthy.
# ---------------------------------------------------------------------------
def evaluate_health_signal(observed_metrics):
    raise NotImplementedError("TODO 1: implement evaluate_health_signal")


# ---------------------------------------------------------------------------
# TODO 2: decide_reconciliation_action
#
# `desired_state` is the full loaded desired_state.json dict. It has
# "canary_traffic_pct" (the currently-declared traffic percentage) and
# "ramp_steps" (a sorted list like [5, 25, 100] -- the promotion path).
# `trusted`, `healthy`, `reasons` are exactly what evaluate_health_signal
# returned.
#
# Return a tuple: (action, target_pct, reasons)
#   - action: one of the strings "ADVANCE", "HOLD", "ROLLBACK", "PROMOTE".
#   - target_pct: the canary_traffic_pct the NEXT desired state should
#     declare.
#   - reasons: usually just pass the `reasons` argument straight through,
#     except for the "already fully promoted" PROMOTE case below.
#
# Logic, in this order:
#   1. If not trusted: return ("HOLD", current_pct, reasons) -- current_pct
#      is desired_state["canary_traffic_pct"], UNCHANGED. Stop here.
#   2. If trusted but not healthy: return ("ROLLBACK", 0, reasons). Stop
#      here.
#   3. Otherwise (trusted AND healthy), find every step in
#      desired_state["ramp_steps"] that is strictly greater than
#      current_pct.
#        - If current_pct is already >= 100, OR there are no such steps
#          left: return ("PROMOTE", 100, [<a new reason string>] + reasons),
#          where the new reason string is:
#          "canary is already at 100% traffic and metrics are healthy -- "
#          "finalize it as the new stable version"
#        - Otherwise, take the SMALLEST remaining step (`next_step`).
#          - If next_step >= 100: return ("PROMOTE", 100, reasons).
#          - Else: return ("ADVANCE", next_step, reasons).
# ---------------------------------------------------------------------------
def decide_reconciliation_action(desired_state, trusted, healthy, reasons):
    raise NotImplementedError("TODO 2: implement decide_reconciliation_action")


# ---------------------------------------------------------------------------
# TODO 3: build_next_desired_state
#
# `desired_state` is the full loaded desired_state.json dict. `action` is
# one of "ADVANCE", "HOLD", "ROLLBACK", "PROMOTE" (whatever
# decide_reconciliation_action returned). `target_pct` is the target
# percentage it also returned.
#
# Return a NEW dict (don't mutate the input -- start with
# `next_state = dict(desired_state)` to get a shallow copy) representing
# what desired_state.json should say AFTER this reconciliation decision.
# This is the whole point of the exercise: the reconciliation action isn't
# just a printed verdict, it's the NEXT commit to the file Git treats as
# the source of truth (Session 8.3's principle, made concrete).
#
#   - "ADVANCE": set canary_traffic_pct = target_pct. Set status =
#     "canarying".
#   - "PROMOTE": set canary_traffic_pct = 100. Set status = "stable". Set
#     stable_version = desired_state["canary_version"] (the canary becomes
#     the new stable version). Set canary_version = None (there's no
#     canary in flight anymore).
#   - "ROLLBACK": set canary_traffic_pct = 0. Set status = "rolled_back".
#     Leave canary_version AS IS -- don't delete it. A rolled-back canary
#     is still a fact worth keeping visible in Git history, not silently
#     erased.
#   - "HOLD": set status = "canarying". Leave canary_traffic_pct
#     UNCHANGED (don't set it to target_pct here -- for HOLD, target_pct
#     equals the current value anyway, but the point is nothing about the
#     rollout state actually changes on a HOLD).
#
# Raise ValueError(f"unknown action: {action!r}") for anything else.
# ---------------------------------------------------------------------------
def build_next_desired_state(desired_state, action, target_pct):
    raise NotImplementedError("TODO 3: implement build_next_desired_state")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(desired_state, observed_metrics, action, target_pct, reasons, next_state):
    service = desired_state["service"]
    print("GitOps Canary Reconciliation")
    print("============================")
    print(f"Service:          {service}")
    print(f"Stable version:   {desired_state['stable_version']}")
    print(f"Canary version:   {desired_state['canary_version']}")
    print(f"Declared (Git):   canary at {desired_state['canary_traffic_pct']}% traffic, "
          f"status={desired_state['status']}")

    observed = observed_metrics["observed"]
    thresholds = observed_metrics["thresholds"]
    print(f"Observed (live):  sample_size={observed['sample_size']} "
          f"(min required {thresholds['min_sample_size']}), "
          f"error_rate={observed['error_rate']:.1%} "
          f"(ceiling {thresholds['max_error_rate']:.1%}), "
          f"eval_score={observed['eval_score']:.2f} "
          f"(floor {thresholds['min_eval_score']:.2f})")
    print()
    print(f"Decision: {action} -> canary_traffic_pct = {target_pct}")
    print("Reasons:")
    for reason in reasons:
        print(f"  - {reason}")
    print()
    print("Updated desired_state (the next Git commit this reconciliation implies):")
    print(json.dumps(next_state, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Reconcile a GitOps-declared canary rollout against observed metrics."
    )
    parser.add_argument("desired_state", help="path to desired_state.json (declared state)")
    parser.add_argument("observed_metrics", help="path to observed_metrics.json (observed state)")
    parser.add_argument(
        "--out",
        default="desired_state.next.json",
        help="where to write the updated desired state (default: desired_state.next.json, "
             "so the original input is never silently overwritten)",
    )
    args = parser.parse_args()

    desired_state = load_json(args.desired_state)
    observed_metrics = load_json(args.observed_metrics)

    if desired_state["service"] != observed_metrics["service"]:
        print(
            f"ERROR: desired_state is for service "
            f"{desired_state['service']!r} but observed_metrics is for "
            f"{observed_metrics['service']!r} -- refusing to reconcile "
            f"mismatched inputs."
        )
        return 2
    if desired_state["canary_version"] != observed_metrics["canary_version"]:
        print(
            f"ERROR: desired_state's canary_version "
            f"{desired_state['canary_version']!r} does not match "
            f"observed_metrics's canary_version "
            f"{observed_metrics['canary_version']!r} -- these metrics "
            f"are not for the canary Git currently declares."
        )
        return 2

    trusted, healthy, reasons = evaluate_health_signal(observed_metrics)
    action, target_pct, reasons = decide_reconciliation_action(
        desired_state, trusted, healthy, reasons
    )
    next_state = build_next_desired_state(desired_state, action, target_pct)

    print_report(desired_state, observed_metrics, action, target_pct, reasons, next_state)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(next_state, f, indent=2)
        f.write("\n")
    print(f"\nWrote updated desired state to {args.out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
