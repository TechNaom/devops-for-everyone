# Exercise — Session 3.4: CI for Machine Learning

## Model Validation Gate

**Goal:** Build a runnable, stdlib-only version of the CI gate described in the lesson — evaluate a candidate classifier against a pinned golden dataset, compute accuracy, and fail (non-zero exit code) if that accuracy is below an absolute floor OR has regressed by more than a set amount from a stored baseline. This is exactly the mechanism that blocks a bad model/prompt change from merging, the same way a failing unit test blocks an ordinary code merge.

The "classifier" here is a small rule-based ticket-priority classifier (urgent vs. normal) standing in for a trained model or an LLM prompt — the gate logic around it is identical either way, and keeping the classifier rule-based means this exercise needs no API key, no GPU, and no third-party libraries.

### Instructions

1. Open `starter.py`
2. Fill in the four TODOs:
   - `classify_ticket(text)` — rule-based urgent/normal classifier using `URGENT_KEYWORDS`
   - `compute_accuracy(dataset, classify_fn)` — fraction of the golden dataset classified correctly
   - `load_baseline(path)` — read the stored baseline accuracy, or `None` on a first run
   - `save_baseline(accuracy, path)` — write the current accuracy as the new baseline
   - `run_gate(update_baseline)` — tie it all together: compute accuracy, check the absolute floor, check the regression-vs-baseline condition, print a report, and return `True`/`False`
3. Run it: `python starter.py` (no API key needed, no third-party libraries — pure Python standard library, runs completely offline)
4. Run it again with `python starter.py --update-baseline` to save the current run's accuracy as the new baseline — this is the same action as promoting a model to production after it clears the gate.

### What "done well" looks like

On the provided `GOLDEN_DATASET`, a correctly implemented `classify_ticket` should score **100% accuracy** — every keyword was chosen so the rule-based classifier gets every example right. That's deliberate: it means a passing run should look clean, so you can then break something on purpose (see Task 5 below) and watch the gate actually catch it, instead of guessing whether your implementation is right.

The script should exit with status code `0` when the gate passes and `1` when it fails or when `run_gate()` isn't implemented yet — check this with `echo $?` (bash) or `echo $LASTEXITCODE` (PowerShell) right after running it. A real CI system uses exactly this exit code to decide whether to allow a merge.

### Free/open path

Entirely offline — no API calls, no keys, nothing to sign up for. This is a pure Python exercise you can run anywhere Python 3 is installed.

### Task 5 — Debug the Reasoning

Delete a couple of keywords from `URGENT_KEYWORDS` (for example, remove `"down"` and `"outage"`) and re-run `python starter.py` (with your TODOs filled in). Two things to notice and explain in your own words:

1. The accuracy drops below 100%, and — depending on how far it drops — the gate may now fail the absolute-floor check, the regression check, or both.
2. If you already ran `--update-baseline` once at 100% accuracy, a weakened classifier scoring, say, 85% will fail the **regression** check (more than 2 points below the 100% baseline) even though 85% would clear the **absolute floor** of 75% comfortably on its own. Explain why a real team would want both checks rather than just the floor — what would a floor-only gate have let through here?

### Optional stretch goal

Add a few of your own labeled examples to `GOLDEN_DATASET` — pick a support-ticket domain you know and write both `urgent` and `normal` examples. Re-run the gate and see whether your classifier's keyword list needs updating to keep scoring well. This is a hands-on taste of exactly the "golden dataset drifting out of date" problem the lesson (and Session 1.4) both describe.

## Solution

See `codebase/solutions/week-03/session-3.4/` for a complete, runnable reference implementation, including a sample `baseline_metrics.json` representing a "current production model" already scoring 90% on this golden set.
