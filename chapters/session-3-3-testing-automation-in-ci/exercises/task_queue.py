"""A tiny in-memory background task queue.

This is deliberately small, but it's the same shape as real production code
you'll see backing a CI worker pool, a job scheduler, or an async task
runner: work gets submitted, runs on a background thread, and callers poll
for a status. Nothing in this file is buggy — the flakiness for this
exercise lives entirely in how the tests in test_task_queue.py exercise it.
"""

import threading


class TaskQueue:
    """Runs submitted work on a background thread; callers poll status()."""

    def __init__(self):
        self._statuses = {}
        self._lock = threading.Lock()

    def submit(self, task_id, work_fn, *args, **kwargs):
        """Kick off work_fn(*args, **kwargs) in the background under task_id."""
        with self._lock:
            self._statuses[task_id] = "pending"

        def _run():
            work_fn(*args, **kwargs)
            with self._lock:
                self._statuses[task_id] = "done"

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

    def status(self, task_id):
        """Return 'pending', 'done', or 'unknown' for a submitted task id."""
        with self._lock:
            return self._statuses.get(task_id, "unknown")


def unique_tags(raw_tags):
    """Return the de-duplicated set of tags for a job.

    Callers should never depend on the iteration order of the result --
    Python does not guarantee any particular order for a set.
    """
    return set(raw_tags)


class ShoppingCart:
    """A minimal cart: add items, check how many are in it."""

    def __init__(self):
        self.items = []

    def add(self, item):
        self.items.append(item)

    def __len__(self):
        return len(self.items)
