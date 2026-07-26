"""
Reference solution -- Session 3.4 Project: Metric History Trend Gate

Pro-path build: the exercise's gate compares only the CURRENT run against
the single most recent baseline. That catches a sharp one-run regression,
but it is structurally blind to a slow, multi-run decline where every
individual step is small enough to stay inside the regression tolerance --
each run looks "fine" compared to the one right before it, while the model
has drifted meaningfully worse over the last several runs. This is a
real, more subtle pattern than a hard threshold catches: several small,
individually-tolerable regressions compounding into a real quality drop
nobody's single-run gate ever flagged.

This script tracks accuracy across multiple simulated CI runs (stored in
metrics_history.json), evaluates a new candidate run, and adds a SECOND
check on top of the exercise's hard gate: a trend check that compares the
average of the last few runs against the average of the several runs
before that, and flags a WARNING if the rolling average has dropped by
more than a set amount -- even when the hard gate (floor + single-step
regression) passes cleanly.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python solution.py
Run: python solution.py --update-history   (appends this run's accuracy to
metrics_history.json, so the next run compares against it)
"""

import json
import os
import sys

# --- Golden evaluation dataset -----------------------------------------
# Same pinned golden dataset as the Core-path exercise -- see that
# exercise's README for why a validation gate needs a stable, versioned
# dataset to compare against.

GOLDEN_DATASET = [
    {"text": "The production database is down and customers cannot check out", "label": "urgent"},
    {"text": "We are experiencing a full site outage right now", "label": "urgent"},
    {"text": "Customer data may have been exposed, please investigate immediately", "label": "urgent"},
    {"text": "Payment processing is broken for all users as of ten minutes ago", "label": "urgent"},
    {"text": "This is a security incident, we need someone on this asap", "label": "urgent"},
    {"text": "The API is returning 500 errors for every request", "label": "urgent"},
    {"text": "We cannot access our account and we are losing sales right now", "label": "urgent"},
    {"text": "Critical: the login page has been down since this morning", "label": "urgent"},
    {"text": "Data loss reported on the main dashboard, please help immediately", "label": "urgent"},
    {"text": "Our entire team is locked out and this is blocking a live demo", "label": "urgent"},
    {"text": "Could you clarify how the monthly billing cycle works", "label": "normal"},
    {"text": "I would like to update my shipping address for future orders", "label": "normal"},
    {"text": "Is there a way to export my report as a spreadsheet", "label": "normal"},
    {"text": "What is the difference between the two subscription plans", "label": "normal"},
    {"text": "Can you add a new team member to our workspace", "label": "normal"},
    {"text": "I have a small question about how discounts are applied", "label": "normal"},
    {"text": "Just checking on the status of a feature request from last month", "label": "normal"},
    {"text": "Would like some guidance on customizing the dashboard layout", "label": "normal"},
    {"text": "Please let me know when the next product update is planned", "label": "normal"},
    {"text": "Looking for documentation on the reporting API", "label": "normal"},
]

# This run's candidate classifier has quietly lost two keywords compared to
# the exercise's full-strength version -- "down" and "critical" -- the kind
# of small, easy-to-miss change (a prompt edit, a rule tweak, a retraining
# run on slightly different data) that a real team might not even notice
# they made. It still clears the absolute floor and the single-step
# regression check. It should NOT clear a trend check.
URGENT_KEYWORDS = [
    "outage", "urgent", "asap", "immediately",
    "security incident", "data loss", "cannot access", "broken",
    "500 errors", "locked out", "exposed",
]

HISTORY_FILE = os.path.join(os.path.dirname(__file__), "metrics_history.json")

MIN_ACCURACY = 0.75          # absolute floor, same as the exercise
MAX_REGRESSION = 0.02        # single-step regression tolerance, same as the exercise

TREND_WINDOW = 3             # how many recent runs count as "recent" and "prior"
TREND_ALERT_THRESHOLD = 0.03  # rolling-average drop that triggers a trend warning


def classify_ticket(text):
    """Rule-based classifier -- see URGENT_KEYWORDS above for this run's
    (weakened) keyword list."""
    text_lower = text.lower()
    if any(keyword in text_lower for keyword in URGENT_KEYWORDS):
        return "urgent"
    return "normal"


def compute_accuracy(dataset, classify_fn):
    """Fraction (0.0-1.0) of `dataset` examples classified correctly."""
    if not dataset:
        return 0.0
    correct = sum(
        1 for example in dataset
        if classify_fn(example["text"]) == example["label"]
    )
    return correct / len(dataset)


def load_history(path=HISTORY_FILE):
    """Load the list of past runs' accuracy scores, oldest first. Returns
    an empty list if no history file exists yet."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_history(history, path=HISTORY_FILE):
    """Persist the full history list back to disk."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def hard_gate_check(current_accuracy, history):
    """The exercise's gate, unchanged: an absolute floor, and a regression
    check against only the single most recent run. Returns a list of
    failure reason strings (empty list = pass)."""
    failure_reasons = []

    if current_accuracy < MIN_ACCURACY:
        failure_reasons.append(
            f"accuracy {current_accuracy:.1%} is below the absolute floor of {MIN_ACCURACY:.1%}"
        )

    if history:
        last_run = history[-1]
        min_allowed = last_run - MAX_REGRESSION
        if current_accuracy < min_allowed:
            failure_reasons.append(
                f"accuracy {current_accuracy:.1%} regressed more than {MAX_REGRESSION:.1%} "
                f"below the most recent run ({last_run:.1%}); minimum allowed: {min_allowed:.1%}"
            )

    return failure_reasons


def compute_trend(history_with_current, window=TREND_WINDOW):
    """Compare the average of the most recent `window` runs against the
    average of the `window` runs before that. Returns None if there isn't
    enough history yet (need at least 2 * window runs, including the
    current one), otherwise a dict with recent_avg, prior_avg, drop, and
    whether the drop crosses TREND_ALERT_THRESHOLD."""
    if len(history_with_current) < window * 2:
        return None

    recent = history_with_current[-window:]
    prior = history_with_current[-window * 2:-window]

    recent_avg = sum(recent) / window
    prior_avg = sum(prior) / window
    drop = prior_avg - recent_avg

    return {
        "recent_avg": recent_avg,
        "prior_avg": prior_avg,
        "drop": drop,
        "flagged": drop >= TREND_ALERT_THRESHOLD,
    }


def run_gate(update_history=False):
    """Run the full Pro-path gate: the exercise's hard checks, PLUS a
    rolling-average trend check that can catch a slow multi-run decline
    even when every individual step passed the hard gate on its own."""
    history = load_history()
    current_accuracy = compute_accuracy(GOLDEN_DATASET, classify_ticket)
    combined = history + [current_accuracy]

    hard_failures = hard_gate_check(current_accuracy, history)
    trend = compute_trend(combined)

    print("=== Metric History Trend Gate ===")
    print(f"Golden dataset size: {len(GOLDEN_DATASET)} labeled examples")
    print()
    print("Run history (oldest -> newest, including this run):")
    for i, acc in enumerate(combined, start=1):
        marker = "  <- this run" if i == len(combined) else ""
        print(f"  run {i}: {acc:.1%}{marker}")
    print()

    print("-- Hard gate (absolute floor + single-step regression) --")
    if hard_failures:
        print("FAIL:")
        for reason in hard_failures:
            print(f"  - {reason}")
    else:
        print(f"PASS -- {current_accuracy:.1%} clears the floor and the single-step regression check.")
    print()

    print(f"-- Trend check (last {TREND_WINDOW} runs vs. previous {TREND_WINDOW}) --")
    if trend is None:
        print(f"Not enough history yet -- need at least {TREND_WINDOW * 2} runs to compute a trend.")
    else:
        print(f"Prior {TREND_WINDOW}-run average:  {trend['prior_avg']:.2%}")
        print(f"Recent {TREND_WINDOW}-run average: {trend['recent_avg']:.2%}")
        print(f"Rolling-average drop:      {trend['drop']:.2%}   (alert threshold: {TREND_ALERT_THRESHOLD:.0%})")
        if trend["flagged"]:
            print()
            print("WARNING: gradual downward trend detected across recent runs.")
            print("-> No single run regressed past the hard threshold, but the model has")
            print("   been quietly getting worse over several runs in a row. This does not")
            print("   block the merge by itself -- it should page a human to look at *why*")
            print("   accuracy has been sliding, before it eventually crosses the hard floor.")
        else:
            print("No concerning trend -- recent runs are holding steady relative to prior runs.")

    if update_history and not hard_failures:
        history.append(current_accuracy)
        save_history(history)
        print()
        print(f"-> History updated with this run's accuracy ({current_accuracy:.1%}).")

    return not hard_failures


def main():
    update_history = "--update-history" in sys.argv
    passed = run_gate(update_history=update_history)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
