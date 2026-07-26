# Session 3.1 Project: Rebalance an Inverted Pyramid

`test_checkout_e2e.py` in this folder tests a small checkout module
(`checkout.py`) — and it's deliberately bad. It's almost entirely
"full-flow" tests: build an order, run it through validation, tax,
shipping, and a simulated payment charge, then assert on the result. There
is exactly **one** true unit test in the whole file. This is the inverted
pyramid the lesson describes, made concrete and runnable.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install pytest
pytest test_checkout_e2e.py -v --durations=0
```

Everything currently passes — this isn't a debugging exercise, it's a
diagnosis-and-rebalancing one. Read `checkout.py` and `test_checkout_e2e.py`
in full before doing anything else.

## The task

1. **Fill in `rebalancing-plan-template.md`** — classify every existing
   test, decide what layer it actually belongs at, and identify the two
   worst offenders with a specific, cost-based justification (not just
   "this one feels slow").
2. **Refactor the two worst offenders** into a new file, `test_checkout.py`,
   in this same directory — proper, fast, isolated unit tests against the
   one function each test is really trying to verify.
3. Optionally, go further: rebalance the *entire* suite, not just the two
   worst offenders, and keep exactly one true full-flow test with an
   explicit comment justifying why it earns its place.

## Why this is a Pro-path project, not a Core exercise

The Core exercise (fill the missing pyramid layer) asks you to add tests at
the right layer to code that has none yet. This project asks the harder,
more realistic question: given a test suite that already exists, is
comprehensive on paper, and passes — where is it actually costing the team
more than it's protecting them, and what's the specific, defensible plan to
fix that without just deleting coverage? That's the question a working
architect gets handed far more often than "write tests from scratch,"
because most real systems already have a test suite; the question is almost
always whether it's the right shape.

## Checking your work

Compare your plan and refactor against
[`solution/rebalancing-plan-solution.md`](solution/rebalancing-plan-solution.md)
and [`solution/test_checkout.py`](solution/test_checkout.py). Your specific
test names and wording should differ — what matters is whether you (a)
correctly identified which tests were really testing single-function logic
buried inside an expensive full-flow wrapper, (b) named a real, specific
cost for each worst offender (not a vague "this is slow"), and (c) kept at
least one genuine full-flow test with an explicit reason, rather than
concluding every full-flow test should disappear entirely.
