"""
checkout.py -- the small "app" under test for the Session 3.1 Pro-path
project. This file is deliberately simple; the point of the project isn't
this code, it's the TEST SUITE built against it (see test_checkout_e2e.py).

Don't edit this file. Your job is entirely in the test suite.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

TAX_RATES = {
    "US-CA": 0.0725,
    "US-OR": 0.0,
    "US-NY": 0.08,
    "EU-DE": 0.19,
}

# Flat per-kg shipping rate by region, in dollars.
SHIPPING_RATE_PER_KG = {
    "US-CA": 1.10,
    "US-OR": 1.10,
    "US-NY": 1.35,
    "EU-DE": 2.40,
}

REQUIRED_ADDRESS_FIELDS = ("line1", "city", "region", "postal_code")


class InvalidAddressError(Exception):
    pass


class PaymentDeclinedError(Exception):
    pass


def validate_address(address: dict) -> bool:
    """Return True if `address` has every required field, non-empty."""
    for field_name in REQUIRED_ADDRESS_FIELDS:
        if not address.get(field_name):
            return False
    if address["region"] not in TAX_RATES:
        return False
    return True


def calculate_tax(subtotal: float, region: str) -> float:
    if region not in TAX_RATES:
        raise ValueError(f"unsupported region: {region}")
    return round(subtotal * TAX_RATES[region], 2)


def apply_shipping_rule(weight_kg: float, region: str) -> float:
    if region not in SHIPPING_RATE_PER_KG:
        raise ValueError(f"unsupported region: {region}")
    if weight_kg <= 0:
        raise ValueError("weight_kg must be positive")
    # Flat handling fee plus per-kg rate.
    return round(2.50 + weight_kg * SHIPPING_RATE_PER_KG[region], 2)


@dataclass
class LineItem:
    name: str
    price: float
    weight_kg: float
    qty: int = 1

    @property
    def line_total(self) -> float:
        return round(self.price * self.qty, 2)

    @property
    def line_weight(self) -> float:
        return round(self.weight_kg * self.qty, 2)


@dataclass
class Order:
    address: dict
    items: list[LineItem] = field(default_factory=list)

    def add_item(self, name: str, price: float, weight_kg: float, qty: int = 1) -> None:
        self.items.append(LineItem(name=name, price=price, weight_kg=weight_kg, qty=qty))

    def subtotal(self) -> float:
        return round(sum(item.line_total for item in self.items), 2)

    def total_weight(self) -> float:
        return round(sum(item.line_weight for item in self.items), 2)

    def finalize(self) -> dict:
        """Combine address validation, tax, and shipping into one summary.
        This is the "wiring" that a real bug is at least as likely to hide
        in as any one of the individual pure functions it calls.
        """
        if not validate_address(self.address):
            raise InvalidAddressError(f"invalid address: {self.address}")

        region = self.address["region"]
        subtotal = self.subtotal()
        tax = calculate_tax(subtotal, region)
        shipping = apply_shipping_rule(self.total_weight(), region)
        total = round(subtotal + tax + shipping, 2)

        return {
            "subtotal": subtotal,
            "tax": tax,
            "shipping": shipping,
            "total": total,
        }


def fake_payment_gateway_charge(amount: float) -> dict:
    """Stand-in for a real external payment gateway call.

    In a real system this is a network call to a live (often staging)
    payment processor that can genuinely take seconds. Here it's simulated
    with a short sleep so the exercise still *behaves* like a slow external
    dependency without actually making the test suite take real minutes to
    run -- the point being made is about the SHAPE of the test suite built
    around a call like this, not the literal wall-clock time.
    """
    time.sleep(0.05)  # stands in for real network latency
    if amount <= 0:
        raise PaymentDeclinedError("cannot charge a non-positive amount")
    return {"status": "charged", "amount": amount}
