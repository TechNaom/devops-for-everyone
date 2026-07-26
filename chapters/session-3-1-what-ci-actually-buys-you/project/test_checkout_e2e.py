"""
test_checkout_e2e.py -- the DELIBERATELY BAD test suite for the Session 3.1
Pro-path project.

This is not a bug in the assignment -- it's the assignment. Every test in
this file drives a "full checkout flow" end to end: build an Order, call
finalize(), then call the (simulated) payment gateway, and assert on the
final result. That's a legitimate thing to test *once or twice*. Here it's
almost the ONLY thing being tested -- there is exactly one true unit test
in the whole file, and eight slow, overlapping, hard-to-diagnose
"E2E-style" tests doing all the real work.

Run it once, as-is, and time it:
    pytest test_checkout_e2e.py -v --durations=0

Then read project/README.md for your actual task -- you are not meant to
leave this file as-is.
"""

import time

import pytest

from checkout import Order, fake_payment_gateway_charge


def _run_full_checkout(address, cart_items, expected_total_min=None):
    """Shared "full flow" helper every test below calls. Notice this
    helper itself is already a design smell worth flagging in your
    rebalancing plan: every test funnels through the same heavyweight path,
    even the ones that are really only trying to check ONE narrow thing
    (a tax rate, a shipping fee, an address rule).
    """
    order = Order(address=address)
    for name, price, weight, qty in cart_items:
        order.add_item(name, price, weight, qty=qty)

    summary = order.finalize()
    charge = fake_payment_gateway_charge(summary["total"])

    # Simulates additional "UI settle time" a real browser-driven E2E test
    # would spend waiting on a confirmation page to render.
    time.sleep(0.05)

    if expected_total_min is not None:
        assert summary["total"] >= expected_total_min
    return summary, charge


CA_ADDRESS = {"line1": "1 Market St", "city": "SF", "region": "US-CA", "postal_code": "94105"}
OR_ADDRESS = {"line1": "2 Pine St", "city": "Portland", "region": "US-OR", "postal_code": "97201"}
NY_ADDRESS = {"line1": "3 Broadway", "city": "NYC", "region": "US-NY", "postal_code": "10007"}
DE_ADDRESS = {"line1": "4 Hauptstr.", "city": "Berlin", "region": "EU-DE", "postal_code": "10115"}


def test_checkout_single_item_california():
    summary, charge = _run_full_checkout(
        CA_ADDRESS,
        [("widget", 20.0, 1.0, 1)],
    )
    # Bundles subtotal + tax + shipping + payment into one blob of asserts --
    # if any ONE of these is wrong, you get a single failure with no hint
    # about which part broke.
    assert summary["subtotal"] == 20.0
    assert summary["tax"] == 1.45
    assert summary["shipping"] == 3.60
    assert summary["total"] == 25.05
    assert charge["status"] == "charged"


def test_checkout_single_item_oregon_no_tax():
    summary, charge = _run_full_checkout(
        OR_ADDRESS,
        [("widget", 20.0, 1.0, 1)],
    )
    assert summary["tax"] == 0.0
    assert summary["total"] == 23.60
    assert charge["status"] == "charged"


def test_checkout_multi_item_new_york():
    summary, charge = _run_full_checkout(
        NY_ADDRESS,
        [("widget", 20.0, 1.0, 2), ("gizmo", 15.0, 0.5, 1)],
    )
    assert summary["subtotal"] == 55.0
    assert summary["tax"] == 4.40
    assert summary["shipping"] == round(2.50 + 2.5 * 1.35, 2)
    assert charge["status"] == "charged"


def test_checkout_germany_higher_tax_rate():
    summary, charge = _run_full_checkout(
        DE_ADDRESS,
        [("widget", 20.0, 1.0, 1)],
    )
    assert summary["tax"] == 3.80
    assert charge["status"] == "charged"


def test_checkout_heavy_item_shipping_scales_with_weight():
    summary, charge = _run_full_checkout(
        CA_ADDRESS,
        [("dumbbell", 40.0, 10.0, 1)],
    )
    assert summary["shipping"] == round(2.50 + 10.0 * 1.10, 2)
    assert charge["status"] == "charged"


def test_checkout_large_order_total_is_reasonable():
    summary, charge = _run_full_checkout(
        CA_ADDRESS,
        [("widget", 20.0, 1.0, 5), ("gizmo", 15.0, 0.5, 3)],
        expected_total_min=100.0,
    )
    assert charge["status"] == "charged"
    assert summary["total"] > summary["subtotal"]


def test_checkout_rejects_invalid_address_via_full_flow():
    # An address-validation rule, buried inside a full end-to-end run --
    # this is the kind of thing a direct unit test of validate_address()
    # would catch in milliseconds, tested here through the most expensive
    # path available instead.
    bad_address = {"line1": "", "city": "SF", "region": "US-CA", "postal_code": "94105"}
    order = Order(address=bad_address)
    order.add_item("widget", 20.0, 1.0, qty=1)
    with pytest.raises(Exception):
        order.finalize()


def test_checkout_payment_declined_for_free_item_via_full_flow():
    # Similarly, "does a zero-dollar charge get declined" is really a
    # one-line unit test of fake_payment_gateway_charge() -- here it's
    # wrapped in a full order build first.
    order = Order(address=CA_ADDRESS)
    # A "free sample" item drives subtotal + tax + shipping to work out
    # such that, combined with a coupon-like adjustment elsewhere in a
    # bigger system, a $0 charge could occur. We simulate that directly:
    summary, charge = _run_full_checkout(
        CA_ADDRESS,
        [("widget", 0.0, 0.01, 1)],
    )
    # This "flow" happens to still charge something (shipping+tax), so it
    # doesn't even really exercise the decline path it claims to -- another
    # symptom of testing everything through one heavyweight lens instead of
    # directly testing the one behavior (decline on non-positive amount)
    # that actually matters here.
    assert charge["status"] == "charged"


# The one true unit test in this file -- notice how much faster and more
# direct it is than everything above it.
def test_apply_shipping_rule_rejects_zero_weight():
    from checkout import apply_shipping_rule
    with pytest.raises(ValueError):
        apply_shipping_rule(0, "US-CA")
