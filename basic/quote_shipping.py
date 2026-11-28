"""Delivery calculations for catalog product records."""

import math


def shipping_total(product: dict, quantity: int) -> int:
    """Charge 300 cents per started kilogram of total shipment weight."""
    return math.ceil(product["weight_grams"] * quantity / 1000) * 300
