"""Merchandise calculations for catalog product records."""


def merchandise_total(product: dict, quantity: int) -> int:
    """Return integer cents for a positive quantity."""
    return product["unit_price_cents"] * quantity
