# Solution Reference: Session 3.6 — Week 3 Lab

Most of this exercise runs and verifies itself locally — `pytest`, `flake8`, and `model_gate.py` either pass or they don't, with no ambiguity. What's here is the reference for the two parts that benefit from a worked example to compare against: the fix for the Task 5 debug exercise, and a concrete log of what all three pipeline scenarios actually look like end to end.

## Files

- **`ci-fixed.yml`** — the Task 5 debug exercise's workflow (`buggy-ci.yml` in the exercise folder), with both bugs fixed: `needs: unit-tests` restored on the `model-gate` job, and every job/step given a real, specific name instead of a generic one. See the comment block at the bottom of the file for exactly what changed and why.
- **`sample-run-log.md`** — the exact console output (job by job) for three scenarios: everything passing, a broken unit test triggering fail-fast (so `model-gate` never runs at all), and a passing unit-test job paired with a regressed model that fails the accuracy gate with a specific, readable breakdown.

## What "done well" looks like here, concretely

Compare your own fixed workflow and your own CI run logs against these references and check for the specific things Part 3 of the chapter calls out, not just "does it pass":

- Does `model-gate` in your workflow explicitly declare `needs: unit-tests` — and if you break a unit test on a real PR, does the model-gate job visibly never start, rather than running anyway?
- Are your job names and step names specific enough that a failure notification alone (before opening any log) tells a teammate which system broke — "Model validation gate (golden dataset)" rather than "model check"?
- When you point `model_gate.py` at a worse model, does the failure output include the accuracy number, the required threshold, and which specific golden-dataset rows were misclassified — or does it just say something failed?

The underlying service and model-gate code themselves don't have a separate "solution" version, because the exercise scaffold already ships fully working versions of both — the thing actually being practiced in this lab is wiring and verifying the pipeline around them, which is what these two files are reference material for.
