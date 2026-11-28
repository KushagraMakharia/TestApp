"""Calculate checkout totals in decimal currency units."""

from decimal import Decimal, ROUND_HALF_UP


def calculate_checkout(lines: list[dict], discount_percent: int) -> dict:
    subtotal = sum(
        (Decimal(line["unit_price"]) * line["quantity"] for line in lines),
        Decimal("0"),
    )
    discount_rate = Decimal(discount_percent // 100)
    total = (subtotal * (1 - discount_rate)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return {"subtotal": str(subtotal), "total": str(total), "currency": "USD"}
