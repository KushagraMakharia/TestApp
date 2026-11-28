"""Product records use integer cents and grams at the catalog boundary."""


def get_quote_product() -> dict:
    return {"sku": "otter-mug", "unit_price_cents": 1250, "weight_grams": 750}
