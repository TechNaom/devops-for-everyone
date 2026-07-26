# Session 3.1 Exercise: Fill the Missing Pyramid Layer

This exercise is deliberately not "write more unit tests." `pricing.py` already
has solid unit-test coverage for its two pure functions (`apply_discount` and
`format_price`) in `test_pricing.py` — read those first, they're the pattern.
What's missing is coverage for two things that specifically call for
**integration-level** tests, not unit tests, and your job is to recognize why
and write the right kind of test for each.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install pytest
pytest test_pricing.py -v
```

You should see the 6 existing unit tests pass. The two TODO sections are
commented out — that's expected until you fill them in.

## The task

### TODO 1 — `Cart.total()`

`Cart.total()` combines three already-unit-tested pieces (`Cart.add_item()`/
`subtotal()`, `apply_discount()`, `format_price()`) into one result. Every
individual piece can pass its own unit test while `total()` still has a bug
in exactly how they're wired together — e.g. the coupon percent applied to
the wrong number, or applied at the wrong step. That's precisely what an
integration test is for: verifying real components collaborate correctly,
not re-verifying any one component's internal logic.

Write tests that build a real `Cart`, add real items, and check `total()`
both with a coupon applied and with no coupon applied.

### TODO 2 — `load_catalog()`

`load_catalog()` touches a real file and a real JSON parser. Testing it
without touching the real filesystem (e.g. mocking `open()`) would defeat
the point — you'd be testing your mock, not the actual collaboration
between your code and the outside world. Use pytest's `tmp_path` fixture
(or the provided `catalog_sample.json` / `catalog_broken.json`) to test:

1. The happy path (a well-formed file loads correctly).
2. A missing file raises `CatalogError`, not a raw `FileNotFoundError`.
3. A malformed JSON file raises `CatalogError`, not a raw `JSONDecodeError`.

## Why this is the point of the exercise, not a side note

The lesson's core argument is that the testing pyramid isn't "unit tests are
good, always write more of them" — it's that **each kind of behavior calls
for a specific layer**, and putting a test at the wrong layer either wastes
effort (mocking away the filesystem to "unit test" `load_catalog`, when the
filesystem interaction is the entire point) or misses real bugs (unit-testing
`apply_discount` and `format_price` separately tells you nothing about
whether `Cart.total()` wires them together correctly). Recognizing *which*
layer a given piece of behavior belongs at is the actual skill this session
is teaching — writing the test itself is the easy part once you've made that
call correctly.

## Checking your work

Compare against
[`codebase/solutions/week-03/session-3.1/`](../../../solutions/week-03/session-3.1/)
once you've made a genuine attempt. Your test names and exact assertions
don't need to match — what matters is: did you test `Cart.total()`'s
collaboration (not re-test its pieces in isolation), and did you test
`load_catalog()` against a real file (not a mock), covering the happy path
and both failure modes?
