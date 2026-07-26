# Exercise: Diagnose and Fix a Genuinely Flaky Test Suite

This is a hands-on, code-based exercise. You're handed a small production
module (`task_queue.py`) and a test suite (`test_task_queue.py`) that is
**deliberately flaky** — three tests, three different real-world root causes.
Nothing is wrong with the production code. Everything wrong is in how the
tests are written.

## Setup

```
pip install pytest
cd codebase/exercises/week-03/session-3.3
pytest -q test_task_queue.py
```

Run that a handful of times. You will not see the same result every time.

## Step 1 — See the flakiness for yourself

Don't take the chapter's word for it — reproduce it.

```bash
# bash / zsh
for i in $(seq 1 20); do pytest -q test_task_queue.py::test_task_completes_quickly || true; done
```

```powershell
# PowerShell
1..20 | ForEach-Object { pytest -q test_task_queue.py::test_task_completes_quickly }
```

You should see a mix of passes and failures — commonly somewhere around
40-60% failing, though the exact split will vary by machine. That mix, with
zero code changes between runs, *is* the definition of a flaky test.

Then try running one test from the cart pair completely on its own:

```
pytest -q test_task_queue.py::test_cart_can_add_second_item
```

Notice this one fails **every single time** when run alone, even though it
passes when the whole file runs together in order. A test that only passes
because of what ran before it is not a passing test — it's a test with a
hidden, undeclared dependency.

Finally, try the tag-ordering test a few times with different hash seeds:

```bash
PYTHONHASHSEED=0 pytest -q test_task_queue.py::test_unique_tags_ordering
PYTHONHASHSEED=1 pytest -q test_task_queue.py::test_unique_tags_ordering
PYTHONHASHSEED=2 pytest -q test_task_queue.py::test_unique_tags_ordering
```

Different seeds (which is exactly what happens across different CI runs,
since Python randomizes the hash seed per process by default) produce a
different iteration order for the same set — which is the whole bug.

## Step 2 — Diagnose each one

For each of the three tests, write down (a comment above the test is fine):

1. Which of the four classic root causes is responsible — a timing
   assumption, shared mutable state, a real network dependency, or an
   unordered-collection comparison?
2. Why the test sometimes passes anyway — what has to be true about timing,
   execution order, or hash seed for it to pass by luck?

## Step 3 — Fix each one for real

Rewrite `test_task_queue.py` (or work in a copy) so that:

- **`test_task_completes_quickly`** no longer uses a fixed `time.sleep()` to
  guess how long the job takes. Replace it with a polling wait-condition
  that checks repeatedly, up to a real timeout, and fails only if the job
  genuinely never finishes in a generous window.
- **`test_unique_tags_ordering`** no longer asserts on set iteration order.
  Compare against another `set` (or sorted list of both sides), since what
  actually matters is *which* tags are present, not what order they come out
  in.
- **`test_cart_starts_with_one_item`** and **`test_cart_can_add_second_item`**
  no longer share one `ShoppingCart` instance across tests. Give each test
  its own fresh cart (a local variable, or a `pytest` fixture with function
  scope) so each test is fully independent and can pass or fail on its own,
  in any order, run alone or together.

## Step 4 — Prove it

Re-run the same loops from Step 1 against your fixed version. You should now
see:

- `test_task_completes_quickly` passing 20/20 times.
- `test_cart_can_add_second_item` passing whether run alone or with the full
  suite.
- `test_unique_tags_ordering` passing under every `PYTHONHASHSEED` value.

## Debug the Reasoning

A teammate's fix for `test_task_completes_quickly` is to change
`time.sleep(0.15)` to `time.sleep(5)`. Explain, in your own words, why this
"fix" doesn't actually remove the flakiness — it only makes the test slower
and less likely to fail, while still being wrong in principle. What's the
qualitative difference between "less likely to fail" and "genuinely
deterministic," and why does that difference matter once this test is one
of thousands running in a CI pipeline under unpredictable load?

## Checking your work

Compare against the reference solution in
[`codebase/solutions/week-03/session-3.3/`](../../../solutions/week-03/session-3.3/)
once you've made a genuine attempt. Your exact implementation of the
wait-condition helper or fixture may differ — what matters is that none of
the three tests depend any more on a guessed duration, an assumed execution
order, or an unordered collection's iteration order.
