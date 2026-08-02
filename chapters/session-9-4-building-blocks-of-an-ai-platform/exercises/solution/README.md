# Solution: Training/Serving Skew Detector

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `diff_features(training, serving)` | `(added, missing, common)` sets of feature names | Set difference/intersection on the two dicts' keys, identical in shape to Session 7.1's `diff_keys`. |
| `compute_feature_drift(train_stat, serve_stat)` | A list of four per-metric drift rows (`mean`, `min`, `max`, `null_rate`) | `mean`/`min`/`max` use a **relative** difference (`abs(serving - train) / max(abs(train), 1e-9)`), flagged past `SKEW_THRESHOLD` (0.15). `null_rate` uses an **absolute** difference (it's already a 0..1 proportion), flagged past `NULL_RATE_SKEW_THRESHOLD` (0.02). |
| `classify_feature(drift_rows)` | One of `"LIKELY_SKEW"`, `"EXPECTED_VARIANCE"`, `"STABLE"` | Any flagged row is an automatic `LIKELY_SKEW`. Otherwise, any row whose diff crosses the lower `VARIANCE_THRESHOLD`/`NULL_RATE_VARIANCE_THRESHOLD` (but not the skew threshold) makes it `EXPECTED_VARIANCE`. Everything below both thresholds is `STABLE`. |

## Sample input / output

Given this repo's `training_feature_stats.json` and
`serving_feature_stats.json` (six shared features, one feature missing from
serving, one feature untracked in training):

```
$ python skew_detector.py training_feature_stats.json serving_feature_stats.json
Training/Serving Skew Report
=============================

MISSING FROM SERVING (model trained on these, live traffic has none):
  - email_open_rate_30d: present in training but absent from live serving stats -- the model was trained on this feature and the serving path isn't producing it at all right now. Likely a broken or skipped pipeline step.

UNTRACKED IN TRAINING (serving computes these, training never saw them):
  - loyalty_tier_score: present in serving traffic but not in the training pipeline -- either a new feature that hasn't been backfilled into training yet, or a feature the serving path is computing that training never saw.

avg_order_value_30d  ->  STABLE
    mean       train=82.4000    serving=83.9500    rel_diff=1.88%
    min        train=0.0000     serving=0.0000     rel_diff=0.00%
    max        train=940.1500   serving=912.4000   rel_diff=2.95%
    null_rate   train=0.0040  serving=0.0060  abs_diff=0.0020

cart_abandon_rate  ->  EXPECTED_VARIANCE
    mean       train=0.2700     serving=0.3100     rel_diff=14.81%
    min        train=0.0000     serving=0.0000     rel_diff=0.00%
    max        train=1.0000     serving=1.0000     rel_diff=0.00%
    null_rate   train=0.0010  serving=0.0020  abs_diff=0.0010

days_since_last_purchase  ->  LIKELY_SKEW
    mean       train=14.2000    serving=11.6000    rel_diff=18.31% <-- FLAGGED
    min        train=0.0000     serving=0.0000     rel_diff=0.00%
    max        train=365.0000   serving=365.0000   rel_diff=0.00%
    null_rate   train=0.0050  serving=0.0410  abs_diff=0.0360 <-- FLAGGED

discount_used_rate  ->  STABLE
    mean       train=0.1800     serving=0.1850     rel_diff=2.78%
    min        train=0.0000     serving=0.0000     rel_diff=0.00%
    max        train=1.0000     serving=1.0000     rel_diff=0.00%
    null_rate   train=0.0000  serving=0.0000  abs_diff=0.0000

num_orders_30d  ->  EXPECTED_VARIANCE
    mean       train=3.1000     serving=3.2500     rel_diff=4.84%
    min        train=0.0000     serving=0.0000     rel_diff=0.00%
    max        train=42.0000    serving=39.0000    rel_diff=7.14%
    null_rate   train=0.0000  serving=0.0000  abs_diff=0.0000

Summary
-------
LIKELY_SKEW (1): days_since_last_purchase
EXPECTED_VARIANCE (2): cart_abandon_rate, num_orders_30d
STABLE (2): avg_order_value_30d, discount_used_rate
```

## Why each classification comes out the way it does

- **`days_since_last_purchase` — `LIKELY_SKEW`.** Its mean shifted by
  18.31% (well past the 15% skew threshold) and its null rate jumped from
  0.5% to 4.1% — a 3.6-percentage-point jump, almost double the 2-point
  skew threshold. Two independently flagged metrics on the same feature is
  exactly the signature the lesson's worked scenario describes: a
  timezone-handling change on the live serving path (dropping a
  local-timezone conversion step) that silently diverges from what the
  offline training pipeline still computes, both shifting the feature's
  central tendency *and* increasing how often it fails to compute a value
  at all (edge cases near timezone/date boundaries becoming nulls instead
  of valid numbers).
- **`cart_abandon_rate` — `EXPECTED_VARIANCE`.** Its mean moved by 14.81%
  — real, and worth a second look — but it lands just under the 15% skew
  threshold, and nothing else about the feature (min, max, null_rate) is
  more than trivially different. This is exactly the "small/expected
  variance, not an alarm" case the exercise asks you to distinguish from a
  likely bug — normal week-to-week fluctuation in a proportion feature is
  expected; a single day's cohort of users behaving slightly differently
  doesn't need an incident opened.
- **`num_orders_30d` — `EXPECTED_VARIANCE`.** Its `max` moved by 7.14% and
  its mean by 4.84% — both comfortably inside "notable but not alarming."
  Order counts naturally fluctuate week to week with typical shopping
  behavior; this is the shape of what a feature *should* look like when
  nothing is actually broken.
- **`avg_order_value_30d` and `discount_used_rate` — `STABLE`.** Every
  metric's diff is small (under 3% relative, under the null-rate variance
  threshold) — these two features look, statistically, like the same
  distribution training saw.
- **`email_open_rate_30d` — missing from serving entirely**, which is
  arguably a more urgent finding than any of the skew classifications
  above: the model was trained expecting this feature and the live
  serving path isn't producing it at all, meaning every live prediction is
  either missing this input or silently substituting some default the
  model was never trained to expect.
- **`loyalty_tier_score` — untracked in training**, the mirror-image
  problem: a feature the serving path computes today has no corresponding
  history in the training data, meaning if it's ever wired into the
  model's inputs, there's no offline baseline to have validated it
  against in the first place.

## Verifying this script and its data

```
python -m py_compile skew_detector.py
python skew_detector.py training_feature_stats.json serving_feature_stats.json
```

Both commands were run against this solution to produce the output above
verbatim.
