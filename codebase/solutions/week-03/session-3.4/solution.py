"""
Reference solution -- Session 3.4: CI for Machine Learning

Model Validation Gate (Core-path exercise)

A runnable, stdlib-only version of the CI gate described in the lesson --
evaluate a candidate classifier against a pinned golden dataset, compute
accuracy, and fail (non-zero exit code) if that accuracy is below an
absolute floor OR has regressed by more than a set amount from a stored
baseline.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python solution.py
Run: python solution.py --update-baseline   (saves the current run's accuracy
as the new baseline for the next comparison, same as promoting a model)
"""

import json
import os
import sys

# --- Golden evaluation dataset ----------------------------------------------
# A fixed, "pinned" set of labeled examples -- what a real team would call
# their golden dataset. In a real pipeline this would be version-controlled
# (e.g. hashed and tracked with a data-versioning tool) separately from code;
# here it's inlined for simplicity, but treat it as the pinned artifact the
# lesson describes -- it should not casually change between runs.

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

# Keywords a rule-based classifier watches for. This stands in for a trained
# model or an LLM prompt -- the gate around it doesn't care which.
URGENT_KEYWORDS = [
    "down", "outage", "urgent", "asap", "immediately", "critical",
    "security incident", "data loss", "cannot access", "broken",
    "500 errors", "locked out", "exposed",
]

# Where the "current production model's" last known accuracy is stored.
# A real gate would tie this to a specific pinned code+data version; here
# it's a flat JSON file for simplicity.
BASELINE_FILE = os.path.join(os.path.dirname(__file__), "baseline_metrics.json")

# Absolute floor: the candidate must clear this no matter what the baseline is.
MIN_ACCURACY = 0.75

# Regression tolerance: the candidate must not fall more than this many
# percentage points (as a fraction, e.g. 0.02 = 2 points) below the baseline.
MAX_REGRESSION = 0.02


def classify_ticket(text):
    """Rule-based classifier: "urgent" if any keyword in URGENT_KEYWORDS
    appears in `text` (case-insensitive substring match), else "normal"."""
    text_lower = text.lower()
    if any(keyword in text_lower for keyword in URGENT_KEYWORDS):
        return "urgent"
    return "normal"


def compute_accuracy(dataset, classify_fn):
    """Fraction (0.0-1.0) of `dataset` examples where classify_fn(text)
    matches the expected label."""
    if not dataset:
        return 0.0
    correct = sum(
        1 for example in dataset
        if classify_fn(example["text"]) == example["label"]
    )
    return correct / len(dataset)


def load_baseline(path=BASELINE_FILE):
    """Read the baseline dict from `path`, or return None if it doesn't
    exist yet (e.g. the very first run of the gate)."""
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_baseline(accuracy, path=BASELINE_FILE):
    """Write {"accuracy": accuracy} as JSON to `path`."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"accuracy": accuracy}, f, indent=2)


def run_gate(update_baseline=False):
    """Evaluate the candidate classifier against the golden dataset and
    apply both gate conditions: an absolute floor, and a regression check
    against the stored baseline (if one exists). Prints a report and
    returns True if the gate passed, False otherwise."""
    current_accuracy = compute_accuracy(GOLDEN_DATASET, classify_ticket)
    baseline = load_baseline()

    failure_reasons = []

    if current_accuracy < MIN_ACCURACY:
        failure_reasons.append(
            f"accuracy {current_accuracy:.1%} is below the absolute floor of {MIN_ACCURACY:.1%}"
        )

    if baseline is not None:
        min_allowed = baseline["accuracy"] - MAX_REGRESSION
        if current_accuracy < min_allowed:
            failure_reasons.append(
                f"accuracy {current_accuracy:.1%} regressed more than {MAX_REGRESSION:.1%} "
                f"below the production baseline of {baseline['accuracy']:.1%} "
                f"(minimum allowed: {min_allowed:.1%})"
            )

    print("=== Model Validation Gate ===")
    print(f"Golden dataset size: {len(GOLDEN_DATASET)} labeled examples")
    print(f"Candidate accuracy:  {current_accuracy:.1%}")
    print(f"Absolute floor:      {MIN_ACCURACY:.1%}")
    if baseline is not None:
        print(f"Production baseline: {baseline['accuracy']:.1%}   (max regression allowed: {MAX_REGRESSION:.1%})")
    else:
        print("Production baseline: none recorded yet (first run)")
    print()

    if failure_reasons:
        print("FAIL -- this candidate does not clear the gate:")
        for reason in failure_reasons:
            print(f"  - {reason}")
        print()
        print("-> Merge/promotion blocked. A human should review this change before proceeding.")
        return False

    print("PASS -- this candidate clears the gate.")
    if update_baseline:
        save_baseline(current_accuracy)
        print(f"-> Baseline updated to {current_accuracy:.1%} for future runs.")
    else:
        print("-> Merge/promotion allowed. Run with --update-baseline to promote this as the new baseline.")
    return True


def main():
    update_baseline = "--update-baseline" in sys.argv
    passed = run_gate(update_baseline=update_baseline)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
