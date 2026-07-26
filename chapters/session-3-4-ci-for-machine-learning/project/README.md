# Session 3.4 Project: Metric History Trend Gate

The Pro-path build for Session 3.4 — extend the exercise's single-run
validation gate into something closer to what a real team would actually
need: a gate that also watches the *trend* across several runs, not just
whether the latest run held up against the one right before it.

## Why a single-run gate isn't enough

The exercise's gate asks one question: "did this run regress more than 2
points from the last one?" That catches a sharp, sudden regression, but
it's structurally blind to a slower failure mode — a model or prompt that
loses a little accuracy on every run, always within tolerance individually,
until it's meaningfully worse than it was six runs ago and nobody's gate
ever said a word. Each step passed. The trend didn't.

## What you'll build

A `compute_trend()` function that compares the average of the last few
runs against the average of the several runs before that, and flags a
**WARNING** — not a hard block — when the rolling average has dropped by
more than `TREND_ALERT_THRESHOLD` (3 percentage points by default), even
when every individual run cleared the hard gate on its own.

## Example run (`python solution.py`)

```
=== Metric History Trend Gate ===
Golden dataset size: 20 labeled examples

Run history (oldest -> newest, including this run):
  run 1: 97.0%
  run 2: 96.0%
  run 3: 95.0%
  run 4: 94.0%
  run 5: 93.0%
  run 6: 92.0%
  run 7: 90.0%  <- this run

-- Hard gate (absolute floor + single-step regression) --
PASS -- 90.0% clears the floor and the single-step regression check.

-- Trend check (last 3 runs vs. previous 3) --
Prior 3-run average:  95.00%
Recent 3-run average: 91.67%
Rolling-average drop:      3.33%   (alert threshold: 3%)

WARNING: gradual downward trend detected across recent runs.
-> No single run regressed past the hard threshold, but the model has
   been quietly getting worse over several runs in a row. This does not
   block the merge by itself -- it should page a human to look at *why*
   accuracy has been sliding, before it eventually crosses the hard floor.
```

Notice run 7's step down from run 6 (92.0% -> 90.0%) is exactly at the
2-point regression tolerance — the hard gate passes it clean. It's only
the 3-run rolling average that reveals this run is part of a six-run slide
from 97% down to 90%, a 7-point decline no single-step check was ever
positioned to see.

## How to run it

No installation and no API key needed:

```bash
python starter.py
```

## What to build

Fill in the two `# TODO` functions in `starter.py`:

- **TODO 1** — `compute_trend`: given the full history plus this run's
  accuracy, return `None` if there isn't enough history yet (fewer than
  `TREND_WINDOW * 2` entries), otherwise compare the average of the most
  recent `TREND_WINDOW` runs against the average of the `TREND_WINDOW` runs
  before that, and return a dict describing the comparison.
- **TODO 2** — `run_gate`: wire together `hard_gate_check()` (already
  provided, unchanged from the exercise) and your `compute_trend()`, print
  a full report, optionally persist the new run to `metrics_history.json`,
  and return whether the **hard** gate passed (a trend warning alone
  should not block a merge by itself — see "Why a warning, not a block"
  below).

## Why a warning, not a block

A hard gate failure (below the floor, or a sharp single-step regression)
blocks a merge automatically, the same way a failing unit test does —
that's an appropriate amount of ceremony for an unambiguous, sudden
problem. A trend warning is different in kind: it's a *signal worth a
human's attention*, not proof that this specific run is unacceptable on
its own. Automatically blocking every merge the moment a rolling average
dips would be a fast way to make the whole gate ignored — the fix belongs
in judgment (should we retrain, should we look at what data or prompt
change is driving the slide, is this actually a golden-dataset staleness
problem in disguise) rather than a robotic auto-block. This is the same
distinction Week 10's AI observability content draws between an alert and
a page: not every signal worth tracking deserves to interrupt someone
immediately.

## Ideas to make it your own (optional stretch goals)

- Add a second, longer trend window (e.g. a 6-run average vs. the 6 runs
  before that) and compare how sensitive each window size is to a slow
  slide versus a single noisy run.
- Instead of a flat rolling-average drop, try fitting a simple trend line
  (even something as basic as "is every one of the last N runs lower than
  the one before it") and reason about which detector you'd trust more in
  a real pipeline, and why.
- Write down, in a comment, who should get paged when a trend warning
  fires versus when a hard gate failure fires — are those genuinely the
  same person, on the same urgency timeline?

## Why this project matters

A hard, single-run gate is necessary but not sufficient — it protects
against a sudden, obvious regression, but it has no memory of anything
before the immediately preceding run, which means a model that degrades
by tiny, individually-defensible increments can slide a long way before
any single check objects. Tracking metric history across runs and
watching the trend, not just the latest data point, is the CI-for-ML
analog of exactly the kind of subtler signal Session 1.4's drift
discussion and Week 10's AI observability content both come back to:
infrastructure can look perfectly healthy, and a single run can look
perfectly fine, while the thing you actually care about — output
quality — has been eroding the whole time.
