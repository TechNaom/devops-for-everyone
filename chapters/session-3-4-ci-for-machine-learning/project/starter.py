"""
Session 3.4 Project: Metric History Trend Gate
See README.md in this folder for the full brief and an example run.

Pro-path build: the exercise's gate compares only the CURRENT run against
the single most recent baseline. That catches a sharp one-run regression,
but it is structurally blind to a slow, multi-run decline where every
individual step is small enough to stay inside the regression tolerance --
each run looks "fine" compared to the one right before it, while the model
has drifted meaningfully worse over the last several runs.

This script tracks accuracy across multiple simulated CI runs (stored in
metrics_history.json), evaluates a new candidate run, and adds a SECOND
check on top of the exercise's hard gate: a trend check that compares the
average of the last few runs against the average of the several runs
before that, and flags a WARNING if the rolling average has dropped by
more than a set amount -- even when the hard gate (floor + single-step
regression) passes cleanly.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python starter.py
"""

import json
import os
import sys

# --- Golden evaluation dataset -----------------------------------------
# Same pinned golden dataset as the Core-path exercise.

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
# run on slightly different data) a real team might not even notice they
# made.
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
    """Rule-based classifier -- see URGENT_KEYWORDS above."""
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
    """TODO: compare the average of the most recent `window` runs against
    the average of the `window` runs before that.

    - If there are fewer than `window * 2` entries in `history_with_current`,
      return None (not enough history to compute a trend yet).
    - Otherwise, slice out the last `window` entries ("recent") and the
      `window` entries before those ("prior"), average each, and return a
      dict: {"recent_avg": ..., "prior_avg": ..., "drop": ..., "flagged": ...}
      where "drop" is prior_avg - recent_avg, and "flagged" is True if
      drop >= TREND_ALERT_THRESHOLD.
    """
    # TODO: implement this
    return None


def run_gate(update_history=False):
    """TODO: tie it all together.

    1. Load history, compute this run's accuracy, and build `combined`
       (history + [current_accuracy]).
    2. Run hard_gate_check() for the floor/single-step-regression checks.
    3. Run compute_trend() on `combined`.
    4. Print a full report: the run history, the hard-gate result, and the
       trend-check result (including the WARNING message if flagged).
    5. If update_history is True and the hard gate passed, append the
       current accuracy to history and save it.
    6. Return True if the hard gate passed (a trend WARNING alone does NOT
       fail the gate -- it's a signal for a human to investigate, not an
       automatic block).
    """
    # TODO: implement this
    return None


def main():
    update_history = "--update-history" in sys.argv
    passed = run_gate(update_history=update_history)

    if passed is None:
        print("run_gate() isn't implemented yet.")
        print("Fill in the TODOs in starter.py, then run this again.")
        sys.exit(1)

    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
