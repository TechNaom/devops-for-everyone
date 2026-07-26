"""Fixed, deterministic version of the Session 3.3 flaky test suite.

Each test below fixes exactly one of the three deliberately-introduced
flaky-test root causes from the exercise version of this file, without
changing what the test is actually verifying:

  1. test_task_completes_quickly -- fixed sleep()  ->  polling wait-condition
  2. test_unique_tags_ordering    -- ordered comparison  ->  set comparison
  3. test_cart_* (shared instance) -- module-level shared object -> per-test
     fixture giving each test its own fresh ShoppingCart

Run this file the same way you ran the flaky one, in a loop, and under
different PYTHONHASHSEED values, to confirm it's now genuinely stable:

    for i in $(seq 1 20); do pytest -q test_task_queue.py || true; done
    PYTHONHASHSEED=0 pytest -q test_task_queue.py::test_unique_tags_ordering
    PYTHONHASHSEED=1 pytest -q test_task_queue.py::test_unique_tags_ordering
"""

import time

import pytest

from task_queue import TaskQueue, ShoppingCart, unique_tags

queue = TaskQueue()


def variable_duration_job(counter):
    """Same stand-in for variable-duration real work as the exercise version."""
    import random

    time.sleep(random.uniform(0.05, 0.3))
    counter["value"] += 1


def wait_until(condition_fn, timeout=5.0, interval=0.02):
    """Poll condition_fn() until it's true or timeout seconds have elapsed.

    This is the general-purpose replacement for "sleep a fixed amount and
    hope" -- it succeeds as soon as the real condition becomes true (often
    faster than a conservative fixed sleep would have been) and only fails
    once a genuinely generous timeout is exceeded, which is an actual signal
    something is wrong rather than a guessed duration losing its bet.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition_fn():
            return True
        time.sleep(interval)
    return False


# ---------------------------------------------------------------------------
# FIX 1: replace the fixed sleep with a real wait-condition + real timeout
# ---------------------------------------------------------------------------
def test_task_completes_quickly():
    counter = {"value": 0}
    queue.submit("job-1", variable_duration_job, counter)

    completed = wait_until(lambda: queue.status("job-1") == "done", timeout=2.0)

    assert completed, f"job-1 did not complete in time, last status={queue.status('job-1')}"
    assert counter["value"] == 1


# ---------------------------------------------------------------------------
# FIX 2: compare sets to sets -- never assert on set iteration order
# ---------------------------------------------------------------------------
def test_unique_tags_ordering():
    tags = unique_tags(["prod", "urgent", "billing", "eu-west"])

    # Order-independent: this is true under every PYTHONHASHSEED, on every
    # Python version, forever -- because it doesn't depend on order at all.
    assert tags == {"prod", "urgent", "billing", "eu-west"}
    assert len(tags) == 4


# ---------------------------------------------------------------------------
# FIX 3: give every test its own fresh ShoppingCart via a fixture
# ---------------------------------------------------------------------------
@pytest.fixture
def cart():
    """A brand-new ShoppingCart for each test that asks for one."""
    return ShoppingCart()


def test_cart_starts_with_one_item(cart):
    cart.add("widget")
    assert len(cart) == 1


def test_cart_can_add_second_item(cart):
    # This test now gets its OWN empty cart -- it no longer depends on
    # test_cart_starts_with_one_item having run first, or at all.
    cart.add("widget")
    cart.add("gadget")
    assert len(cart) == 2
