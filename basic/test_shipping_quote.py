"""Public contracts for catalog pricing, delivery, and the combined quote."""

import asyncio

import pytest

from .api import shipping_quote
from .quote_catalog import get_quote_product
from .quote_pricing import merchandise_total
from .quote_shipping import shipping_total


def test_catalog_contract():
    assert get_quote_product() == {
        "sku": "otter-mug", "unit_price_cents": 1250, "weight_grams": 750,
    }


@pytest.mark.parametrize("quantity, expected", [(1, 1250), (2, 2500), (3, 3750)])
def test_merchandise_contract(quantity, expected):
    assert merchandise_total({"unit_price_cents": 1250}, quantity) == expected


@pytest.mark.parametrize("quantity, expected", [(1, 300), (2, 600), (3, 900), (4, 900)])
def test_delivery_contract(quantity, expected):
    assert shipping_total({"weight_grams": 750}, quantity) == expected


def test_combined_quote():
    assert asyncio.run(shipping_quote(quantity=2)) == {
        "sku": "otter-mug", "quantity": 2,
        "merchandise_cents": 2500, "shipping_cents": 600, "total_cents": 3100,
    }
