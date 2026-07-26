"""
test_checkout.py -- reference rebalancing of test_checkout_e2e.py.

Compare this file's shape against the original: far more tests, each one
asserting exactly one behavior, almost all of them true unit tests against
one function directly. Only ONE genuine full-flow test remains, kept
deliberately and named to say why.

Run with:
    pytest test_checkout.py -v --durations=0
"""

import pytest

from checkout import (
    Order,
    apply_shipping_rule,
    calculate_tax,
    fake_payment_gateway_charge,
    validate_address,
)

CA_ADDRESS = {"line1": "1 Market St", "city": "SF", "region": "US-CA", "postal_code": "94105"}


# ---------------------------------------------------------------------------
# Unit tests -- calculate_tax(). Replaces the tax assertions that used to be
# buried inside 4 separate full-flow tests (CA, OR, NY, DE).
# ---------------------------------------------------------------------------

def test_calculate_tax_california():
    assert calculate_tax(20.0, "US-CA") == 1.45


def test_calculate_tax_oregon_is_zero():
    assert calculate_tax(20.0, "US-OR") == 0.0


def test_calculate_tax_new_york():
    assert calculate_tax(55.0, "US-NY") == 4.40


def test_calculate_tax_germany():
    assert calculate_tax(20.0, "EU-DE") == 3.80


def test_calculate_tax_rejects_unsupported_region():
    with pytest.raises(ValueError):
        calculate_tax(20.0, "US-TX")


# ---------------------------------------------------------------------------
# Unit tests -- apply_shipping_rule(). Replaces the shipping assertions that
# used to be buried inside the "heavy item" and "new york" full-flow tests.
# ---------------------------------------------------------------------------

def test_shipping_rule_light_item_california():
    assert apply_shipping_rule(1.0, "US-CA") == 3.60


def test_shipping_rule_scales_with_weight():
    assert apply_shipping_rule(10.0, "US-CA") == 13.50


def test_shipping_rule_new_york_rate_differs_from_california():
    assert apply_shipping_rule(1.0, "US-NY") != apply_shipping_rule(1.0, "US-CA")


def test_shipping_rule_rejects_zero_weight():
    with pytest.raises(ValueError):
        apply_shipping_rule(0, "US-CA")


def test_shipping_rule_rejects_negative_weight():
    with pytest.raises(ValueError):
        apply_shipping_rule(-1, "US-CA")


def test_shipping_rule_rejects_unsupported_region():
    with pytest.raises(ValueError):
        apply_shipping_rule(1.0, "US-TX")


# ---------------------------------------------------------------------------
# Unit tests -- validate_address(). This is what
# test_checkout_rejects_invalid_address_via_full_flow used to test through
# the most expensive path available. A missing-field rule doesn't need an
# Order, a payment charge, or a 50ms simulated "settle time" to verify.
# ---------------------------------------------------------------------------

def test_validate_address_accepts_complete_address():
    assert validate_address(CA_ADDRESS) is True


def test_validate_address_rejects_missing_line1():
    bad = dict(CA_ADDRESS, line1="")
    assert validate_address(bad) is False


def test_validate_address_rejects_missing_city():
    bad = dict(CA_ADDRESS, city="")
    assert validate_address(bad) is False


def test_validate_address_rejects_unsupported_region():
    bad = dict(CA_ADDRESS, region="US-TX")
    assert validate_address(bad) is False


# ---------------------------------------------------------------------------
# Unit tests -- fake_payment_gateway_charge(). This is what
# test_checkout_payment_declined_for_free_item_via_full_flow was trying (and
# largely failing) to test through a full order build. The actual rule --
# "decline non-positive amounts" -- is one line and needs one direct test.
# ---------------------------------------------------------------------------

def test_payment_gateway_charges_positive_amount():
    result = fake_payment_gateway_charge(10.0)
    assert result == {"status": "charged", "amount": 10.0}


def test_payment_gateway_declines_zero_amount():
    with pytest.raises(Exception):
        fake_payment_gateway_charge(0)


def test_payment_gateway_declines_negative_amount():
    with pytest.raises(Exception):
        fake_payment_gateway_charge(-5.0)


# ---------------------------------------------------------------------------
# Integration test -- Order.finalize(). This one function's own job is
# WIRING validate_address + calculate_tax + apply_shipping_rule together, so
# a test for it is legitimately about collaboration, not pure logic already
# covered above. One test per meaningfully distinct wiring path is enough.
# ---------------------------------------------------------------------------

def test_order_finalize_combines_subtotal_tax_and_shipping():
    order = Order(address=CA_ADDRESS)
    order.add_item("widget", 20.0, 1.0, qty=1)

    summary = order.finalize()

    assert summary == {
        "subtotal": 20.0,
        "tax": 1.45,
        "shipping": 3.60,
        "total": 25.05,
    }


def test_order_finalize_raises_on_invalid_address():
    bad_address = dict(CA_ADDRESS, line1="")
    order = Order(address=bad_address)
    order.add_item("widget", 20.0, 1.0, qty=1)

    with pytest.raises(Exception):
        order.finalize()


# ---------------------------------------------------------------------------
# The ONE genuine full-flow test kept from the original suite.
#
# Every piece above is now covered in isolation, fast and precisely. This
# test exists for a different, narrower reason: verifying that Order.
# finalize()'s output actually flows correctly into
# fake_payment_gateway_charge() end to end -- i.e. that the *seam* between
# checkout math and the payment call is wired correctly, which no unit test
# above actually exercises (each of them stops at finalize() or starts at
# fake_payment_gateway_charge(), never both together). One such test is
# enough to cover that seam; a dozen variations of it, at every tax rate and
# item combination, buys nothing the unit tests above don't already cover
# far faster.
# ---------------------------------------------------------------------------

def test_full_checkout_flow_end_to_end():
    order = Order(address=CA_ADDRESS)
    order.add_item("widget", 20.0, 1.0, qty=1)

    summary = order.finalize()
    charge = fake_payment_gateway_charge(summary["total"])

    assert charge["status"] == "charged"
    assert charge["amount"] == summary["total"]
