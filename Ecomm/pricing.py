from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from .catalog import resolve_variant

FREE_SHIPPING = Decimal("75.00")
DELIVERY = Decimal("6.00")


def money(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def quote(repository, cart):
    lines = []
    subtotal = Decimal("0")
    for line in cart["lines"]:
        product, variant = resolve_variant(repository, line["product_id"], line["sku"])
        amount = Decimal(product["price"]) * line["quantity"]
        subtotal += amount
        lines.append({**line, "name": product["name"], "option": variant["label"], "unit_price": product["price"], "amount": money(amount)})
    code = cart["coupon"]
    promotions = repository.promotions()
    if code and code not in promotions:
        raise HTTPException(400, "That promotion code is not available.")
    discount = (subtotal * Decimal(promotions.get(code, 0)) / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    shipping = Decimal("0") if subtotal >= FREE_SHIPPING or not lines else DELIVERY
    return {"lines": lines, "coupon": code, "subtotal": money(subtotal), "discount": money(discount), "shipping": money(shipping), "total": money(subtotal - discount + shipping), "currency": "USD"}
