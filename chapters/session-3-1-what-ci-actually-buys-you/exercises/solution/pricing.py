"""
pricing.py -- a tiny pricing/cart module for Session 3.1's testing-pyramid
exercise.

This module is intentionally small and has no external dependencies beyond
the Python standard library, so the whole exercise runs with nothing more
than `pip install pytest`.

Functions/classes, roughly in "pyramid order":

- apply_discount(), format_price()   -- pure functions, unit-test territory.
- Cart                               -- several methods collaborating,
                                         integration-test territory once you
                                         exercise them *together*.
- load_catalog()                     -- touches the real filesystem,
                                         integration-test territory.

Don't change the behavior of anything in this file -- your job for this
exercise is entirely in test_pricing.py.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field


class CatalogError(Exception):
    """Raised when a product catalog file can't be loaded or parsed."""


# A tiny table of coupon codes -> percent-off. Real systems would load this
# from a database; a hardcoded dict is plenty for this exercise.
COUPONS = {
    "SAVE10": 10,
    "SAVE25": 25,
    "FRIENDS50": 50,
}


def apply_discount(price: float, percent: float) -> float:
    """Return `price` reduced by `percent` percent, rounded to 2 decimals.

    Pure function, no I/O, no shared state -- classic unit-test material.
    """
    if percent < 0 or percent > 100:
        raise ValueError(f"percent must be between 0 and 100, got {percent}")
    discounted = price * (1 - percent / 100)
    return round(discounted, 2)


def format_price(amount: float) -> str:
    """Format a numeric amount as a display string, e.g. 12.5 -> '$12.50'.

    Also a pure function -- another straightforward unit-test candidate.
    """
    return f"${amount:,.2f}"


@dataclass
class LineItem:
    name: str
    price: float
    qty: int = 1

    @property
    def line_total(self) -> float:
        return round(self.price * self.qty, 2)


@dataclass
class Cart:
    """A shopping cart that collaborates several pieces together:
    LineItem, apply_discount(), and format_price(). Testing any one of
    those pieces alone (already done, see test_pricing.py) doesn't tell you
    whether they *combine* correctly -- that's what makes Cart.total() an
    integration-level concern, not a pure unit-level one.
    """

    items: list[LineItem] = field(default_factory=list)
    _coupon_percent: float = 0.0

    def add_item(self, name: str, price: float, qty: int = 1) -> None:
        self.items.append(LineItem(name=name, price=price, qty=qty))

    def subtotal(self) -> float:
        return round(sum(item.line_total for item in self.items), 2)

    def apply_coupon(self, code: str) -> None:
        """Look up a coupon code and remember its percent-off for total()."""
        if code not in COUPONS:
            raise ValueError(f"unknown coupon code: {code}")
        self._coupon_percent = COUPONS[code]

    def total(self) -> str:
        """Combine subtotal() + apply_discount() + format_price() into the
        final, displayable order total. This is where a bug in how the
        pieces fit together (not in any single piece) would show up.
        """
        subtotal = self.subtotal()
        if self._coupon_percent:
            final = apply_discount(subtotal, self._coupon_percent)
        else:
            final = subtotal
        return format_price(final)


def load_catalog(path: str) -> dict[str, float]:
    """Load a JSON product catalog (name -> price) from a real file on disk.

    Because this genuinely touches the filesystem, a test for this function
    is an integration test even though it's a single function -- it's
    verifying the collaboration between your code and the real filesystem/
    JSON parser, not just in-memory logic.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError as exc:
        raise CatalogError(f"catalog file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CatalogError(f"catalog file is not valid JSON: {path}") from exc

    if not isinstance(data, dict):
        raise CatalogError(f"catalog file must contain a JSON object: {path}")

    return {str(name): float(price) for name, price in data.items()}
