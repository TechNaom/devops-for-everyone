# Exercise: Diagnose and Fix a Genuinely Flaky Test Suite

Download `task_queue.py` and `test_task_queue.py` into the same directory.
`test_task_queue.py` is **deliberately flaky** — three tests, three
different real-world root causes. Nothing is wrong with `task_queue.py`;
everything wrong is in how the tests are written.

## Setup

```
pip install pytest
python -m pytest -q test_task_queue.py
```

## Step 1 — See the flakiness for yourself

Don't take the lesson's word for it — reproduce it:

```bash
for i in $(seq 1 20); do pytest -q test_task_queue.py::test_task_completes_quickly || true; done
```

You should see a mix of passes and failures with zero code changes between
runs — that mix *is* the definition of a flaky test.

Then try running one test completely on its own:

```
pytest -q test_task_queue.py::test_cart_can_add_second_item
```

It fails every time run alone, even though it passes when the file runs
together in order — a hidden, undeclared dependency on execution order.

Finally, run the tag-ordering test under a few different hash seeds:

```bash
PYTHONHASHSEED=0 pytest -q test_task_queue.py::test_unique_tags_ordering
PYTHONHASHSEED=1 pytest -q test_task_queue.py::test_unique_tags_ordering
```

## The task

**Task 1 — Diagnose all three.** For each of the three tests, name which of
the four classic flaky-test root causes is responsible (timing assumption,
shared mutable state, real network dependency, or unordered-collection
comparison) and explain why it sometimes passes anyway.

**Task 2 — Fix the timing test.** Replace the fixed `time.sleep()` in
`test_task_completes_quickly` with a polling wait-condition that checks
repeatedly up to a real timeout, and fails only if the job genuinely never
finishes in a generous window.

**Task 3 — Fix the ordering test.** Rewrite `test_unique_tags_ordering` to
compare sets to sets (or use `len()` and membership checks) instead of
asserting on iteration order.

**Task 4 — Fix the shared-state tests.** Give `test_cart_starts_with_one_item`
and `test_cart_can_add_second_item` each their own fresh `ShoppingCart` (a
local variable, or a `pytest` fixture with function scope) so neither
depends on the other having run first.

**Task 5 (Debug the Reasoning)** — A teammate's fix for
`test_task_completes_quickly` is to change `time.sleep(0.15)` to
`time.sleep(5)`. Explain why this doesn't actually remove the flakiness — it
only makes the test slower and less likely to fail. What's the qualitative
difference between "less likely to fail" and "genuinely deterministic," and
why does it matter once this test is one of thousands running in CI under
unpredictable load?

## Checking your work

Re-run the loops from Step 1 against your fixed version:

- `test_task_completes_quickly` should pass 20/20 times.
- `test_cart_can_add_second_item` should pass whether run alone or with the
  full suite.
- `test_unique_tags_ordering` should pass under every `PYTHONHASHSEED` value.

Compare against `solution.py`, a complete, verified-deterministic rewrite of
the whole suite (also mirrored at
[`codebase/solutions/week-03/session-3.3/`](../../../codebase/solutions/week-03/session-3.3/)).
Your exact implementation of the wait-condition helper or fixture may
differ — what matters is that none of the three tests depend any more on a
guessed duration, an assumed execution order, or an unordered collection's
iteration order.
