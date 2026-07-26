"""
Exercise -- Session 3.4: CI for Machine Learning

Model Validation Gate (Core-path exercise)

Goal: build a runnable, stdlib-only version of the CI gate described in the
lesson -- evaluate a candidate classifier against a pinned golden dataset,
compute accuracy, and fail (non-zero exit code) if that accuracy is below an
absolute floor OR has regressed by more than a set amount from a stored
baseline. This is exactly the mechanism that blocks a bad model/prompt change
from merging, the same way a failing unit test blocks an ordinary code merge.

The "classifier" here is a small rule-based ticket-priority classifier
(urgent vs. normal) standing in for a trained model or an LLM prompt -- the
gate logic around it is identical either way, and keeping the classifier
rule-based means this script needs no API key, no GPU, and no third-party
libraries.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python starter.py
Run again after editing BASELINE_FILE (or deleting it) to see both branches
of the gate.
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
    """TODO: rule-based classifier. Return "urgent" if any keyword in
    URGENT_KEYWORDS appears in `text` (case-insensitive substring match),
    else return "normal".
    """
    # TODO: implement this
    return None


def compute_accuracy(dataset, classify_fn):
    """TODO: run `classify_fn` over every example in `dataset` and return the
    fraction (0.0-1.0) whose predicted label matches the expected "label".
    Return 0.0 for an empty dataset.
    """
    # TODO: implement this
    return None


def load_baseline(path=BASELINE_FILE):
    """TODO: read and return the baseline dict from `path` (JSON with an
    "accuracy" key), or return None if the file doesn't exist yet.
    """
    # TODO: implement this
    return None


def save_baseline(accuracy, path=BASELINE_FILE):
    """TODO: write {"accuracy": accuracy} as JSON to `path`, creating or
    overwriting the file.
    """
    # TODO: implement this
    pass


def run_gate(update_baseline=False):
    """TODO: tie it all together.

    1. Compute current accuracy via compute_accuracy() on GOLDEN_DATASET.
    2. Load the baseline (may be None on a first run).
    3. Fail (build a list of failure reason strings) if:
       - current accuracy < MIN_ACCURACY, OR
       - a baseline exists AND current accuracy < baseline["accuracy"] - MAX_REGRESSION
    4. Print a clear report: current accuracy, baseline accuracy (if any),
       and either "PASS" with no failure reasons, or "FAIL" with each reason.
    5. If update_baseline is True and the gate passed, save the new baseline.
    6. Return True if the gate passed, False if it failed.
    """
    # TODO: implement this
    return None


def main():
    update_baseline = "--update-baseline" in sys.argv
    passed = run_gate(update_baseline=update_baseline)

    if passed is None:
        print("run_gate() isn't implemented yet.")
        print("Fill in the TODOs in starter.py, then run this again.")
        sys.exit(1)

    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
