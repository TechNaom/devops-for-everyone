"""Starter test suite for Session 3.3 -- Testing Automation in CI.

This suite is DELIBERATELY flaky. It contains three tests, each broken by a
different one of the four classic flaky-test root causes covered in the
chapter. Your job: diagnose why each one is non-deterministic, then rewrite
it (in this file, or a copy) so it's genuinely deterministic -- not just
"less likely to fail."

Run it a bunch of times to see the flakiness for yourself, e.g.:

    for i in $(seq 1 20); do pytest -q test_task_queue.py || true; done

or, on Windows PowerShell:

    1..20 | ForEach-Object { pytest -q test_task_queue.py }

You should see test_task_completes_quickly fail some fraction of the time,
and test_cart_can_add_second_item fail whenever it's run by itself (try:
pytest -q test_task_queue.py::test_cart_can_add_second_item).
"""

import random
import time

from task_queue import TaskQueue, ShoppingCart, unique_tags

queue = TaskQueue()


def variable_duration_job(counter):
    """Stand-in for real work whose duration varies -- like a real CI job,
    a real network call, or a real background task would."""
    time.sleep(random.uniform(0.05, 0.3))
    counter["value"] += 1


# ---------------------------------------------------------------------------
# BUG 1: timing dependency (fixed sleep instead of a real wait-condition)
# ---------------------------------------------------------------------------
def test_task_completes_quickly():
    counter = {"value": 0}
    queue.submit("job-1", variable_duration_job, counter)

    time.sleep(0.15)  # <-- assumes the job always finishes within 0.15s

    assert queue.status("job-1") == "done"
    assert counter["value"] == 1


# ---------------------------------------------------------------------------
# BUG 2: unordered collection compared incorrectly
# ---------------------------------------------------------------------------
def test_unique_tags_ordering():
    tags = unique_tags(["prod", "urgent", "billing", "eu-west"])

    # <-- Python sets do not guarantee iteration order; this assumes one
    assert list(tags) == ["prod", "urgent", "billing", "eu-west"]


# ---------------------------------------------------------------------------
# BUG 3: shared mutable state leaking between tests
# ---------------------------------------------------------------------------
shopping_cart = ShoppingCart()  # <-- one instance shared by every test below


def test_cart_starts_with_one_item():
    shopping_cart.add("widget")
    assert len(shopping_cart) == 1


def test_cart_can_add_second_item():
    shopping_cart.add("gadget")
    assert len(shopping_cart) == 2
