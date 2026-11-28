"""Load checkout lines from the sample cart storage format."""

SAMPLE_CART = {
    "lines": [{"sku": "coffee", "unit_price": "19.95", "quantity": "3"}],
    "discount_percent": 10,
}


def load_checkout(cart: dict) -> tuple[list[dict], int]:
    lines = [
        {
            "sku": line["sku"],
            "unit_price": line["unit_price"],
            "quantity": line["quantity"],
        }
        for line in cart["lines"]
    ]
    return lines, cart["discount_percent"]
