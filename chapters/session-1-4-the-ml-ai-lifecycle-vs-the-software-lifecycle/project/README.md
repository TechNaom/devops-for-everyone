# Session 1.4 Project: Multi-Signal Weighted Drift Alert

The Pro-path build for Session 1.4 — extend the exercise's single-signal
drift detector into something closer to what a real team would actually
run: several signals tracked at once, combined into one weighted alert
score, instead of eyeballing a handful of separate numbers every morning
and guessing whether they add up to a real problem.

## What you'll build

A `weighted_alert_score()` pipeline that tracks four independent signals
between a baseline dataset and a current dataset:

1. **`length_shift`** — relative change in average ticket length.
2. **`policy_keyword_shift`** — change in how often "new pricing/policy
   vocabulary" (`tier`, `subscription`, `refund window`) shows up.
3. **`negative_sentiment_keyword_shift`** — change in how often frustrated
   language (`frustrated`, `unacceptable`, `terrible`, ...) shows up.
4. **`question_mark_shift`** — change in how often tickets are phrased as
   confused questions.

Each signal is weighted differently (see `SIGNAL_WEIGHTS` in
`starter.py`) and combined into one `weighted_alert_score`, which is what
actually gets compared against the alert threshold — not any single raw
signal on its own.

## Example run (`python solution.py`)

```
=== Multi-Signal Weighted Drift Alert ===
Baseline tickets: 20   Current tickets: 20

Signal                               Shift   Weight  Contribution
length_shift                        32.9%     0.15        0.049
policy_keyword_shift                55.0%     0.30        0.165
negative_sentiment_keyword_shift    20.0%     0.35        0.070
question_mark_shift                 10.0%     0.20        0.020
-----------------------------------------------------------------
Weighted alert score                                       0.304
Alert threshold: 0.15

ALERT: weighted drift score crossed the threshold.
-> The biggest individual contributor is worth checking first --
   see the per-signal breakdown above before assuming it's all one cause.
```

Notice the four signals genuinely disagree — the question-mark shift is
mild (10%), but the policy-keyword shift is large (55%). That disagreement
is the whole point of tracking multiple signals: a single averaged number
from the core exercise would blur that distinction; the weighted breakdown
here keeps it visible.

## How to run it

No installation and no API key needed:

```bash
python starter.py
```

## What to build

Fill in the three `# TODO` functions in `starter.py`:

- **TODO 1** — `compute_signals`: call the three provided helper functions
  (`average_word_length`, `keyword_frequency`, `question_mark_rate`) and
  assemble their results into one flat dict keyed by signal name — the same
  keys used in `SIGNAL_WEIGHTS`.
- **TODO 2** — `weighted_alert_score`: multiply each signal's shift by its
  configured weight and sum the results. Raise a clear `KeyError` if a
  signal has no matching weight — a typo'd signal name should fail loudly,
  not silently contribute zero.
- **TODO 3** — `flag_alert`: return whether the combined score is at or
  above `ALERT_THRESHOLD`.

## Ideas to make it your own (optional stretch goals)

- Add a fifth signal (e.g. the frequency of a specific product name, or
  the rate of ALL-CAPS words as a crude urgency proxy) and give it its own
  weight.
- Instead of one flat threshold, try alerting at two levels — a lower
  "watch" threshold that just logs, and a higher "page someone" threshold
  — and reason about what score would actually justify waking someone up.
- Write down, in a comment, how you'd actually pick the weights in
  `SIGNAL_WEIGHTS` for a real team: would you tune them against a history
  of past incidents (which signals *actually* preceded a real quality
  drop), or against how much each signal costs to compute? There's no
  single right answer — the exercise is in being able to defend a specific
  choice.

## Why this project matters

The core exercise's single combined signal is a fine starting point, but a
real production system rarely drifts along just one axis at once — length,
vocabulary, and sentiment can all shift independently, by different
amounts, for different underlying reasons. A monitor that only tracks one
blended number either over-alerts (treating a mild shift in one signal as
equivalent to a severe shift in another) or under-alerts (a severe shift in
one signal gets diluted by three calm ones). Weighting signals by how much
they actually matter, and keeping the per-signal breakdown visible instead
of collapsing it into a single mystery number, is the difference between an
alert a team trusts and one they learn to ignore — which is exactly the
kind of judgment call Week 10's AI observability content and Week 12's full
MLOps/LLMOps lifecycle both return to in more depth.
