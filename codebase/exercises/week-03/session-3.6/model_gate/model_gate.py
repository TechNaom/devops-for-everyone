#!/usr/bin/env python
"""Model validation gate.

Scores the current model artifact (model.json) against a small golden
dataset and fails -- non-zero exit code -- if accuracy drops below the
required threshold. This is the same golden-dataset gate pattern
introduced in Session 3.4 ("CI for Machine Learning"), used here as one
job in a real pipeline that a pull request cannot merge past.
"""
import csv
import sys
from pathlib import Path

from classifier import classify, load_model

GOLDEN_DATASET = Path(__file__).parent / "golden_dataset.csv"
ACCURACY_THRESHOLD = 0.85


def load_golden_dataset(path=GOLDEN_DATASET):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def evaluate(rows, model):
    """Return (accuracy, per-row results) for the model against rows."""
    results = []
    correct = 0
    for row in rows:
        predicted = classify(row["text"], model)
        is_correct = predicted == row["label"]
        correct += int(is_correct)
        results.append((row["text"], row["label"], predicted, is_correct))
    accuracy = correct / len(rows) if rows else 0.0
    return accuracy, results


def main():
    # Accept an optional path so this same script can be pointed at a
    # different model artifact -- e.g. `python model_gate.py model_regressed.json`
    # to see the gate actually fail against a worse model, without editing
    # any code. In CI, no argument is passed, so it always checks model.json.
    model_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    model = load_model(model_path) if model_path else load_model()
    rows = load_golden_dataset()
    accuracy, results = evaluate(rows, model)

    print(f"Golden dataset size: {len(rows)}")
    print(f"Accuracy:            {accuracy:.1%}")
    print(f"Required threshold:  {ACCURACY_THRESHOLD:.1%}")
    print()

    for text, expected, predicted, ok in results:
        marker = "OK  " if ok else "MISS"
        print(f"  [{marker}] expected={expected:<11} predicted={predicted:<11} {text[:50]}")

    print()
    if accuracy < ACCURACY_THRESHOLD:
        print(f"FAIL: accuracy {accuracy:.1%} is below the required {ACCURACY_THRESHOLD:.1%} "
              "threshold. This model does not pass the gate.")
        sys.exit(1)

    print(f"PASS: accuracy {accuracy:.1%} meets the required {ACCURACY_THRESHOLD:.1%} threshold.")
    sys.exit(0)


if __name__ == "__main__":
    main()
