"""Expected checkout behavior; two tests intentionally fail until remediation."""

from .checkout_data import SAMPLE_CART, load_checkout
from .checkout_pricing import calculate_checkout


def test_checkout_without_discount():
    result = calculate_checkout(
        [{"unit_price": "19.95", "quantity": 3}], 0
    )
    assert result == {"subtotal": "59.85", "total": "59.85", "currency": "USD"}


def test_checkout_applies_percentage_discount():
    result = calculate_checkout(
        [{"unit_price": "19.95", "quantity": 3}], 10
    )
    assert result["total"] == "53.87"


def test_stored_cart_checkout():
    lines, discount_percent = load_checkout(SAMPLE_CART)
    result = calculate_checkout(lines, discount_percent)
    assert result == {"subtotal": "59.85", "total": "53.87", "currency": "USD"}
