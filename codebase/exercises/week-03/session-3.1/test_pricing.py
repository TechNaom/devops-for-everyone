"""
test_pricing.py -- Session 3.1 exercise: fill the missing pyramid layer.

The unit tests below (for apply_discount and format_price) are already
written for you, and already pass -- read them first. They're a good
example of what "many, fast, isolated" tests look like: each one exercises
a single pure function with no shared state and no I/O.

Your job: add the two missing tests marked with TODO. Both of them are
missing on purpose because they don't belong at the unit layer -- they
each involve *collaboration* between multiple pieces (Cart) or *real* I/O
(load_catalog), which is exactly the kind of thing a unit test, by
definition, isolates away. Write them as integration tests instead: fewer
of them, allowed to be a little slower, exercising the real collaboration.

Run everything with:
    pytest test_pricing.py -v
"""

import pytest

from pricing import (
    Cart,
    CatalogError,
    apply_discount,
    format_price,
    load_catalog,
)


# ---------------------------------------------------------------------------
# Existing unit tests -- fast, isolated, one behavior each.
# These already pass. Read them as the pattern to follow, not to fix.
# ---------------------------------------------------------------------------

def test_apply_discount_basic():
    assert apply_discount(100.0, 10) == 90.0


def test_apply_discount_zero_percent_is_a_no_op():
    assert apply_discount(50.0, 0) == 50.0


def test_apply_discount_rounds_to_two_decimals():
    # 19.99 * (1 - 0.15) = 16.9915 -> should round to 16.99, not 16.9915
    assert apply_discount(19.99, 15) == 16.99


def test_apply_discount_rejects_out_of_range_percent():
    with pytest.raises(ValueError):
        apply_discount(100.0, 150)


def test_format_price_adds_dollar_sign_and_two_decimals():
    assert format_price(12.5) == "$12.50"


def test_format_price_adds_thousands_separator():
    assert format_price(1234.5) == "$1,234.50"


# ---------------------------------------------------------------------------
# TODO 1 -- Cart.total() is missing test coverage entirely.
#
# Cart.total() combines THREE things that already have their own unit
# tests: Cart.add_item()/subtotal(), apply_discount(), and format_price().
# A bug could exist in exactly how those three are wired together inside
# total() (e.g. the coupon percent being applied to the wrong value, or
# applied before/after the wrong step) even though every individual piece
# passes its own unit test in isolation.
#
# Write ONE test (or a small handful) that builds a real Cart, adds a
# couple of real items, applies a real coupon code from pricing.COUPONS,
# and asserts on the final string returned by total(). That's an
# integration test: it's verifying the collaboration, not any one
# function's internal logic.
#
# Also add at least one test for the "no coupon applied" path, so you're
# covering both branches of total()'s behavior.
# ---------------------------------------------------------------------------

# def test_cart_total_with_coupon_applied():
#     ...

# def test_cart_total_with_no_coupon():
#     ...


# ---------------------------------------------------------------------------
# TODO 2 -- load_catalog() has no test coverage at all.
#
# load_catalog() genuinely touches the filesystem and a real JSON parser,
# so testing it means testing a real collaboration between your code and
# the outside world -- that's an integration test, not a unit test, even
# though it's "just one function." Use pytest's built-in `tmp_path` fixture
# (a real temporary directory pytest gives you per-test) to write a small
# JSON file and load it back, rather than mocking `open()` -- mocking away
# the filesystem here would defeat the entire point of this being an
# integration-level test.
#
# Cover at least:
#   1. The happy path: a well-formed catalog file loads correctly.
#   2. A missing file raises CatalogError (not a raw FileNotFoundError).
#   3. A malformed JSON file raises CatalogError (not a raw JSONDecodeError).
#
# Tip: `catalog_sample.json` and `catalog_broken.json` in this folder are
# provided as ready-made fixtures if you'd rather point at those than
# write new files with tmp_path -- either approach is a legitimate
# integration test.
# ---------------------------------------------------------------------------

# def test_load_catalog_happy_path():
#     ...

# def test_load_catalog_missing_file_raises_catalog_error():
#     ...

# def test_load_catalog_malformed_json_raises_catalog_error():
#     ...
