#!/usr/bin/env python3
"""
Training/Serving Skew Detector -- Session 9.4, Building Blocks of an AI
Platform -- reference solution.

Compares `training_feature_stats.json` against `serving_feature_stats.json`
and reports, feature by feature, whether the two distributions look like
small/expected variance or a likely training/serving skew bug.

Run it:

    python skew_detector.py training_feature_stats.json serving_feature_stats.json
"""

import json
import sys

SKEW_THRESHOLD = 0.15
VARIANCE_THRESHOLD = 0.05
NULL_RATE_SKEW_THRESHOLD = 0.02
NULL_RATE_VARIANCE_THRESHOLD = 0.005


def load_stats(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def diff_features(training, serving):
    train_keys = set(training.keys())
    serve_keys = set(serving.keys())
    added = serve_keys - train_keys
    missing = train_keys - serve_keys
    common = train_keys & serve_keys
    return added, missing, common


def compute_feature_drift(train_stat, serve_stat):
    rows = []

    for metric in ("mean", "min", "max"):
        train_value = train_stat[metric]
        serve_value = serve_stat[metric]
        diff = abs(serve_value - train_value) / max(abs(train_value), 1e-9)
        rows.append({
            "metric": metric,
            "train": train_value,
            "serving": serve_value,
            "diff": diff,
            "flagged": diff > SKEW_THRESHOLD,
        })

    train_null = train_stat["null_rate"]
    serve_null = serve_stat["null_rate"]
    null_diff = abs(serve_null - train_null)
    rows.append({
        "metric": "null_rate",
        "train": train_null,
        "serving": serve_null,
        "diff": null_diff,
        "flagged": null_diff > NULL_RATE_SKEW_THRESHOLD,
    })

    return rows


def classify_feature(drift_rows):
    any_flagged = False
    any_variance = False

    for row in drift_rows:
        if row["flagged"]:
            any_flagged = True
            continue
        if row["metric"] == "null_rate":
            if row["diff"] > NULL_RATE_VARIANCE_THRESHOLD:
                any_variance = True
        else:
            if row["diff"] > VARIANCE_THRESHOLD:
                any_variance = True

    if any_flagged:
        return "LIKELY_SKEW"
    if any_variance:
        return "EXPECTED_VARIANCE"
    return "STABLE"


# ---------------------------------------------------------------------------
# Everything below this line is identical to the exercise stub.
# ---------------------------------------------------------------------------

def build_report(training, serving):
    added, missing, common = diff_features(training, serving)
    report = {"added": [], "missing": [], "features": []}

    for name in sorted(added):
        report["added"].append({
            "name": name,
            "note": "present in serving traffic but not in the training pipeline -- "
                    "either a new feature that hasn't been backfilled into training yet, "
                    "or a feature the serving path is computing that training never saw.",
        })

    for name in sorted(missing):
        report["missing"].append({
            "name": name,
            "note": "present in training but absent from live serving stats -- the model "
                    "was trained on this feature and the serving path isn't producing it "
                    "at all right now. Likely a broken or skipped pipeline step.",
        })

    for name in sorted(common):
        drift_rows = compute_feature_drift(training[name], serving[name])
        classification = classify_feature(drift_rows)
        report["features"].append({
            "name": name,
            "classification": classification,
            "drift": drift_rows,
        })

    return report


def print_report(report):
    print("Training/Serving Skew Report")
    print("=============================\n")

    if report["missing"]:
        print("MISSING FROM SERVING (model trained on these, live traffic has none):")
        for item in report["missing"]:
            print(f"  - {item['name']}: {item['note']}")
        print()

    if report["added"]:
        print("UNTRACKED IN TRAINING (serving computes these, training never saw them):")
        for item in report["added"]:
            print(f"  - {item['name']}: {item['note']}")
        print()

    for feature in report["features"]:
        print(f"{feature['name']}  ->  {feature['classification']}")
        for row in feature["drift"]:
            marker = " <-- FLAGGED" if row["flagged"] else ""
            if row["metric"] == "null_rate":
                print(f"    null_rate   train={row['train']:.4f}  serving={row['serving']:.4f}  "
                      f"abs_diff={row['diff']:.4f}{marker}")
            else:
                print(f"    {row['metric']:<10} train={row['train']:<10.4f} serving={row['serving']:<10.4f} "
                      f"rel_diff={row['diff']:.2%}{marker}")
        print()

    likely_skew = [f["name"] for f in report["features"] if f["classification"] == "LIKELY_SKEW"]
    expected = [f["name"] for f in report["features"] if f["classification"] == "EXPECTED_VARIANCE"]
    stable = [f["name"] for f in report["features"] if f["classification"] == "STABLE"]

    print("Summary")
    print("-------")
    print(f"LIKELY_SKEW ({len(likely_skew)}): {', '.join(likely_skew) or 'none'}")
    print(f"EXPECTED_VARIANCE ({len(expected)}): {', '.join(expected) or 'none'}")
    print(f"STABLE ({len(stable)}): {', '.join(stable) or 'none'}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python skew_detector.py <training_feature_stats.json> <serving_feature_stats.json>")
        return 1

    training = load_stats(sys.argv[1])
    serving = load_stats(sys.argv[2])

    report = build_report(training, serving)
    print_report(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
