import pytest

from pricing import apply_discount, discount_rate, shipping_fee, total_price


def test_discount_rate_known_tiers():
    assert discount_rate("standard") == 0.0
    assert discount_rate("silver") == 0.05
    assert discount_rate("gold") == 0.10
    assert discount_rate("platinum") == 0.15


def test_discount_rate_unknown_tier_raises():
    with pytest.raises(ValueError):
        discount_rate("diamond")


def test_apply_discount_gold():
    assert apply_discount(100.00, "gold") == 90.00


def test_apply_discount_standard_is_unchanged():
    assert apply_discount(40.00, "standard") == 40.00


def test_apply_discount_negative_subtotal_raises():
    with pytest.raises(ValueError):
        apply_discount(-5.00, "gold")


def test_shipping_fee_below_threshold():
    assert shipping_fee(20.00) == 4.99


def test_shipping_fee_at_threshold_is_free():
    assert shipping_fee(50.00) == 0.0


def test_shipping_fee_above_threshold_is_free():
    assert shipping_fee(75.00) == 0.0


def test_total_price_includes_shipping_when_under_threshold():
    # $40 at standard tier stays $40, which is under the $50 free-shipping
    # line, so shipping is added on top.
    assert total_price(40.00, "standard") == 44.99


def test_total_price_discount_can_cross_the_free_shipping_line():
    # $55 at gold tier (10% off) discounts to $49.50, which falls *under*
    # the $50 free-shipping threshold -- so the discount itself creates a
    # shipping fee that a naive "check the pre-discount subtotal" version
    # of this function would have missed.
    assert total_price(55.00, "gold") == 54.49


def test_total_price_platinum_stays_free_shipping():
    assert total_price(80.00, "platinum") == 68.00
