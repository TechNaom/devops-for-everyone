#!/usr/bin/env python3
"""
Training/Serving Skew Detector -- Session 9.4, Building Blocks of an AI Platform.

Compares `training_feature_stats.json` (per-feature summary statistics --
mean, min, max, null_rate -- computed by the OFFLINE TRAINING pipeline)
against `serving_feature_stats.json` (the same features' statistics
computed from LIVE SERVING traffic over a recent window) and reports,
feature by feature, whether the two distributions look like small/expected
variance or a likely training/serving skew bug.

This is conceptually the same comparison Session 7.1's infrastructure
drift detector performs -- declared vs. observed, reconciled into a diff
-- applied to feature distributions instead of infrastructure config. No
real feature store or serving system is required. stdlib only.

Run it:

    python skew_detector.py training_feature_stats.json serving_feature_stats.json
"""

import json
import sys

# A relative difference in mean/min/max beyond this fraction is a likely
# skew bug, not ordinary variance (0.15 == 15%).
SKEW_THRESHOLD = 0.15

# A relative difference in mean/min/max below this fraction is close
# enough to call the feature stable (0.05 == 5%). Between VARIANCE_THRESHOLD
# and SKEW_THRESHOLD is "expected variance" -- notable, but not alarming.
VARIANCE_THRESHOLD = 0.05

# null_rate is already a 0..1 proportion, so it's compared with an
# ABSOLUTE difference, not a relative one -- a null rate that moved by
# more than 2 percentage points is a likely skew bug.
NULL_RATE_SKEW_THRESHOLD = 0.02
NULL_RATE_VARIANCE_THRESHOLD = 0.005


def load_stats(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: diff_features
#
# `training` and `serving` are dicts keyed by feature name (each value is
# a dict with mean/min/max/null_rate).
#
# Return (added, missing, common) -- three sets of feature-name strings.
#
#   added   = names present in serving but NOT in training (a feature the
#             serving path computes that training never saw -- often a
#             newly added feature nobody backfilled into training yet)
#   missing = names present in training but NOT in serving (a feature the
#             model was trained on that the live serving path isn't
#             producing at all -- often a broken or skipped pipeline step)
#   common  = names present in BOTH (candidates for statistical drift)
#
# Hint: set(dict.keys()) gives you a set; sets support - and & directly,
# exactly like Session 7.1's diff_keys.
# ---------------------------------------------------------------------------
def diff_features(training, serving):
    raise NotImplementedError("TODO 1: implement diff_features")


# ---------------------------------------------------------------------------
# TODO 2: compute_feature_drift
#
# `train_stat` and `serve_stat` are dicts describing the SAME feature (one
# from each file) -- each has keys "mean", "min", "max", "null_rate".
#
# Return a list of dicts, one per metric, in this exact order:
# ["mean", "min", "max", "null_rate"]. Each dict has keys:
#   "metric"   -- the metric name, e.g. "mean"
#   "train"    -- the training-side value
#   "serving"  -- the serving-side value
#   "diff"     -- how different they are (see below)
#   "flagged"  -- True if this metric alone is enough to call this a
#                 likely skew bug (see thresholds below)
#
# For "mean", "min", "max": compute a RELATIVE difference:
#     diff = abs(serving_value - train_value) / max(abs(train_value), 1e-9)
#   flagged = diff > SKEW_THRESHOLD
#
# For "null_rate": compute an ABSOLUTE difference (it's already 0..1):
#     diff = abs(serving_value - train_value)
#   flagged = diff > NULL_RATE_SKEW_THRESHOLD
#
# Hint: build the list in the fixed metric order given above -- the
# report below depends on that order to read cleanly.
# ---------------------------------------------------------------------------
def compute_feature_drift(train_stat, serve_stat):
    raise NotImplementedError("TODO 2: implement compute_feature_drift")


# ---------------------------------------------------------------------------
# TODO 3: classify_feature
#
# `drift_rows` is the list returned by compute_feature_drift for ONE
# feature. Return one of these three strings:
#
#   "LIKELY_SKEW"        -- any row has flagged == True
#   "EXPECTED_VARIANCE"  -- no row is flagged, but at least one row's
#                            "diff" exceeds VARIANCE_THRESHOLD (for
#                            mean/min/max rows) or
#                            NULL_RATE_VARIANCE_THRESHOLD (for the
#                            null_rate row)
#   "STABLE"             -- neither of the above; every row's diff is
#                            small
#
# Hint: loop over drift_rows once. Track whether anything is flagged, and
# separately whether anything (even unflagged) crossed the lower
# "variance" threshold for its own metric type.
# ---------------------------------------------------------------------------
def classify_feature(drift_rows):
    raise NotImplementedError("TODO 3: implement classify_feature")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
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
