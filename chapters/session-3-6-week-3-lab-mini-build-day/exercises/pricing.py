"""A tiny pricing service: computes a cart's final checkout total after a
loyalty-tier discount and a flat shipping fee.

This is the "application code" half of today's build -- small on purpose,
real on purpose, in the same spirit as Session 1.6's greet.py.
"""

TIERS = {
    "standard": 0.0,
    "silver": 0.05,
    "gold": 0.10,
    "platinum": 0.15,
}

FREE_SHIPPING_THRESHOLD = 50.00
FLAT_SHIPPING_FEE = 4.99


def discount_rate(tier):
    """Return the discount rate (0.0-1.0) for a loyalty tier.

    Raises ValueError for any tier that isn't one of the four known ones --
    silently treating a typo'd tier as "no discount" would be worse than
    failing loudly.
    """
    try:
        return TIERS[tier]
    except KeyError:
        raise ValueError(f"unknown loyalty tier: {tier!r}")


def apply_discount(subtotal, tier):
    """Apply a tier discount to a subtotal. Subtotal must be >= 0."""
    if subtotal < 0:
        raise ValueError("subtotal cannot be negative")
    rate = discount_rate(tier)
    return round(subtotal * (1 - rate), 2)


def shipping_fee(amount):
    """Flat shipping fee, waived at or above the free-shipping threshold."""
    if amount < 0:
        raise ValueError("amount cannot be negative")
    if amount >= FREE_SHIPPING_THRESHOLD:
        return 0.0
    return FLAT_SHIPPING_FEE


def total_price(subtotal, tier):
    """Full checkout total: discounted subtotal + shipping fee on top."""
    discounted = apply_discount(subtotal, tier)
    return round(discounted + shipping_fee(discounted), 2)
