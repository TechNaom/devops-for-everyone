#!/usr/bin/env python3
"""
GitOps Canary Controller -- Session 8.6, Week 8 Lab: Mini Build Day --
reference solution.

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


def evaluate_health_signal(observed_metrics):
    """Decide whether the canary's observed metrics can be trusted, and if
    so, whether they're healthy.

    Returns a tuple: (trusted, healthy, reasons)
      - trusted: bool -- is observed["sample_size"] large enough to act on?
      - healthy: bool -- (only meaningful when trusted) did error_rate and
        eval_score both stay within their thresholds?
      - reasons: list[str] -- explaining whichever verdict was reached.

    Order matters, and mirrors Session 8.5's ramp_decider.py exactly: a
    small sample can't be trusted to prove EITHER a regression or a clean
    bill of health, so sample size is checked first, and short-circuits
    the quality checks entirely when it fails.
    """
    observed = observed_metrics["observed"]
    baseline = observed_metrics["baseline"]
    thresholds = observed_metrics["thresholds"]

    sample_size = observed["sample_size"]
    min_sample_size = thresholds["min_sample_size"]
    if sample_size < min_sample_size:
        reason = (
            f"sample size {sample_size} is below the minimum {min_sample_size} "
            f"needed to trust this slice's metrics yet -- neither a promote "
            f"nor a rollback should be based on this few observations"
        )
        return False, False, [reason]

    reasons = []
    error_rate = observed["error_rate"]
    max_error_rate = thresholds["max_error_rate"]
    if error_rate > max_error_rate:
        reasons.append(
            f"error rate {error_rate:.1%} exceeds the allowed ceiling of "
            f"{max_error_rate:.1%} (baseline is {baseline['error_rate']:.1%})"
        )

    eval_score = observed["eval_score"]
    min_eval_score = thresholds["min_eval_score"]
    if eval_score < min_eval_score:
        reasons.append(
            f"eval score {eval_score:.2f} is below the floor of "
            f"{min_eval_score:.2f} (baseline is {baseline['eval_score']:.2f})"
        )

    healthy = len(reasons) == 0
    if healthy:
        reasons = [
            f"sample size {sample_size} is adequate; error rate "
            f"{error_rate:.1%} and eval score {eval_score:.2f} are both "
            f"within threshold"
        ]
    return True, healthy, reasons


def decide_reconciliation_action(desired_state, trusted, healthy, reasons):
    """Turn a health signal into one of ADVANCE / HOLD / ROLLBACK / PROMOTE,
    using desired_state's own ramp_steps as the promotion path (8.1's
    ALLOW/BLOCK/NEEDS_APPROVAL release-gate shape, applied to a rollout
    already in flight rather than a single release).

    Returns a tuple: (action, target_pct, reasons)
      - action: one of "ADVANCE", "HOLD", "ROLLBACK", "PROMOTE"
      - target_pct: the canary_traffic_pct the NEXT desired state should
        declare (None only never happens -- every action has a target).
      - reasons: passed through from evaluate_health_signal, or a new
        reason for PROMOTE's "nothing left to advance to" case.
    """
    current_pct = desired_state["canary_traffic_pct"]
    ramp_steps = desired_state["ramp_steps"]

    if not trusted:
        return "HOLD", current_pct, reasons

    if not healthy:
        return "ROLLBACK", 0, reasons

    # Healthy and trusted -- find the next step strictly above current_pct.
    remaining_steps = [step for step in ramp_steps if step > current_pct]

    if current_pct >= 100 or not remaining_steps:
        return "PROMOTE", 100, [
            "canary is already at 100% traffic and metrics are healthy -- "
            "finalize it as the new stable version"
        ] + reasons

    next_step = remaining_steps[0]
    if next_step >= 100:
        return "PROMOTE", 100, reasons

    return "ADVANCE", next_step, reasons


def build_next_desired_state(desired_state, action, target_pct):
    """Build the updated desired_state.json-shaped dict this decision
    implies -- this is the whole point of the exercise: the reconciliation
    action isn't just a printed verdict, it's the NEXT commit to the file
    Git treats as the source of truth (Session 8.3's principle, made
    concrete). A caller who only reads this script's stdout and never
    writes this dict back to Git has thrown away the one artifact that
    actually matters.
    """
    next_state = dict(desired_state)

    if action == "ADVANCE":
        next_state["canary_traffic_pct"] = target_pct
        next_state["status"] = "canarying"

    elif action == "PROMOTE":
        next_state["canary_traffic_pct"] = 100
        next_state["status"] = "stable"
        next_state["stable_version"] = desired_state["canary_version"]
        next_state["canary_version"] = None

    elif action == "ROLLBACK":
        next_state["canary_traffic_pct"] = 0
        next_state["status"] = "rolled_back"
        # canary_version is deliberately left in place, not deleted -- a
        # rolled-back canary is still a fact worth keeping visible in Git
        # history, not silently erased.

    elif action == "HOLD":
        next_state["status"] = "canarying"
        # canary_traffic_pct is deliberately unchanged.

    else:
        raise ValueError(f"unknown action: {action!r}")

    return next_state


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
