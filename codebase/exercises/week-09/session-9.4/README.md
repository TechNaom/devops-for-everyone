# Exercise: Training/Serving Skew Detector

**Session:** 9.4 — Building Blocks of an AI Platform
**Format:** Self-paced, stdlib-only Python — no real feature store or serving system needed.

## The idea

This chapter's whole point is that training/serving skew is silent — a
feature computed one way offline and a slightly different way live doesn't
throw an error anywhere, it just quietly feeds the model a different
distribution than it was trained on. This exercise has you build the
detection half of that problem: a script that compares
`training_feature_stats.json` (summary statistics from the offline
training pipeline) against `serving_feature_stats.json` (the same
features' statistics from live serving traffic) and classifies every
shared feature as **STABLE**, **EXPECTED_VARIANCE**, or **LIKELY_SKEW** —
distinguishing small, normal statistical noise from a real skew bug worth
investigating.

This is the same declared-vs-observed comparison shape as Session 7.1's
infrastructure drift detector (`declared_infra.json` vs.
`observed_state.json`), applied one layer up — feature distributions
instead of infrastructure config.

## Files

- `training_feature_stats.json` — per-feature summary stats (`mean`,
  `min`, `max`, `null_rate`) computed by the offline training pipeline.
- `serving_feature_stats.json` — the same features' stats, computed from
  live serving traffic over a recent window.
- `skew_detector.py` — the script you'll complete. Three `TODO` functions
  are left for you to fill in; loading, CLI parsing, and report printing
  are done for you.

## Your task

Open `skew_detector.py` and complete the three `TODO` functions:

1. `diff_features(training, serving)` — return `(added, missing, common)`
   sets of feature names: features only in serving, only in training, and
   in both.
2. `compute_feature_drift(train_stat, serve_stat)` — for one feature,
   return a list of per-metric drift rows (`mean`, `min`, `max`,
   `null_rate`), each with a computed difference and whether it's flagged.
3. `classify_feature(drift_rows)` — combine those rows into one verdict:
   `LIKELY_SKEW`, `EXPECTED_VARIANCE`, or `STABLE`.

Once all three are implemented, running:

```
python skew_detector.py training_feature_stats.json serving_feature_stats.json
```

should print a full per-feature report plus a summary.

## Sample output (from the reference solution)

The given data models a recommendation model's feature set. Six features
are shared between training and serving; one (`email_open_rate_30d`) is
missing from live serving entirely, and one (`loyalty_tier_score`) shows
up in serving but was never part of training:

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

`days_since_last_purchase` is this exercise's version of the lesson's
worked scenario — a feature whose mean shifted by over 18% and whose
null rate more than sextupled between training and serving, exactly the
signature you'd see if a timezone-handling refactor on the live serving
path silently diverged from what the offline training pipeline still
computes. `cart_abandon_rate` sits just under the skew threshold — a real
but modest shift, flagged as worth watching rather than an alarm.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-09/session-9.4/`](../../solutions/week-09/session-9.4/)
— run the reference `skew_detector.py` against the same files and confirm
your output matches.

## Verifying it actually runs

```
python -m py_compile skew_detector.py
python skew_detector.py training_feature_stats.json serving_feature_stats.json
```

The first command confirms your script is syntactically valid. The second
should print the full report above once your three `TODO`s are
implemented — no stack traces.
