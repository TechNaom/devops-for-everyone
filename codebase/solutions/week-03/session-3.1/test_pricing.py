"""
test_pricing.py -- Session 3.1 reference solution.

Same six pre-existing unit tests as the exercise starter, plus the two
missing pieces filled in at the layer the lesson argues they belong at:
Cart.total() as an integration test (multiple collaborating pieces), and
load_catalog() as an integration test (real filesystem + real JSON parser).

Run with:
    pytest test_pricing.py -v
"""

import json

import pytest

from pricing import (
    Cart,
    CatalogError,
    apply_discount,
    format_price,
    load_catalog,
)


# ---------------------------------------------------------------------------
# Unit tests -- fast, isolated, one behavior each.
# ---------------------------------------------------------------------------

def test_apply_discount_basic():
    assert apply_discount(100.0, 10) == 90.0


def test_apply_discount_zero_percent_is_a_no_op():
    assert apply_discount(50.0, 0) == 50.0


def test_apply_discount_rounds_to_two_decimals():
    assert apply_discount(19.99, 15) == 16.99


def test_apply_discount_rejects_out_of_range_percent():
    with pytest.raises(ValueError):
        apply_discount(100.0, 150)


def test_format_price_adds_dollar_sign_and_two_decimals():
    assert format_price(12.5) == "$12.50"


def test_format_price_adds_thousands_separator():
    assert format_price(1234.5) == "$1,234.50"


# ---------------------------------------------------------------------------
# Integration tests -- Cart.total() collaboration.
#
# Each individual piece (subtotal math, apply_discount, format_price) is
# already unit-tested above. These tests exist purely to verify they're
# WIRED TOGETHER correctly inside total() -- that's a different question
# than whether any one of them works in isolation, and it's exactly the
# class of bug a pure unit-test suite would never catch.
# ---------------------------------------------------------------------------

def test_cart_total_with_coupon_applied():
    cart = Cart()
    cart.add_item("wireless mouse", 24.99, qty=2)   # 49.98
    cart.add_item("usb-c hub", 34.0, qty=1)          # 34.00
    # subtotal = 83.98
    cart.apply_coupon("SAVE10")                       # 10% off

    assert cart.subtotal() == 83.98
    assert cart.total() == format_price(apply_discount(83.98, 10))
    assert cart.total() == "$75.58"


def test_cart_total_with_no_coupon():
    cart = Cart()
    cart.add_item("mechanical keyboard", 89.5, qty=1)

    assert cart.total() == "$89.50"


def test_cart_apply_coupon_rejects_unknown_code():
    cart = Cart()
    cart.add_item("wireless mouse", 24.99)
    with pytest.raises(ValueError):
        cart.apply_coupon("NOT-A-REAL-CODE")


# ---------------------------------------------------------------------------
# Integration tests -- load_catalog() against the real filesystem.
#
# Deliberately NOT mocking `open()` here: the entire point of testing this
# function is verifying the real collaboration between our code, the real
# filesystem, and the real JSON parser. Mocking any of that away would mean
# testing our mock instead of the actual integration.
# ---------------------------------------------------------------------------

def test_load_catalog_happy_path(tmp_path):
    catalog_file = tmp_path / "catalog.json"
    catalog_file.write_text(json.dumps({"widget": 9.99, "gadget": 14.5}))

    catalog = load_catalog(str(catalog_file))

    assert catalog == {"widget": 9.99, "gadget": 14.5}


def test_load_catalog_missing_file_raises_catalog_error(tmp_path):
    missing_path = tmp_path / "does-not-exist.json"

    with pytest.raises(CatalogError):
        load_catalog(str(missing_path))


def test_load_catalog_malformed_json_raises_catalog_error(tmp_path):
    bad_file = tmp_path / "broken.json"
    bad_file.write_text("{ this is not valid json,,,")

    with pytest.raises(CatalogError):
        load_catalog(str(bad_file))


def test_load_catalog_against_provided_sample_fixture():
    # Exercising the ready-made fixture files shipped alongside this module
    # is just as legitimate as tmp_path -- both are real files on disk.
    catalog = load_catalog("catalog_sample.json")
    assert catalog["wireless mouse"] == 24.99
    assert "usb-c hub" in catalog


def test_load_catalog_against_provided_broken_fixture():
    with pytest.raises(CatalogError):
        load_catalog("catalog_broken.json")
