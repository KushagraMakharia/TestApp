"""Acceptance criteria for remediation. These fail on the seeded implementation."""
import pytest
from fastapi.testclient import TestClient
from Ecomm.api import create_app


@pytest.fixture
def seasonal(tmp_path):
    with TestClient(create_app(tmp_path / "seasonal.sqlite3", "seasonal")) as client:
        yield client


def add(client, product, sku, quantity=1):
    return client.post("/api/cart/items", json={"product_id": product, "sku": sku, "quantity": quantity})


def test_distinct_product_options_remain_distinct(seasonal):
    assert add(seasonal, "towel", "TW-S").status_code == 200
    response = add(seasonal, "towel", "TW-L")
    assert response.status_code == 200
    lines = response.json()["lines"]
    assert {line["sku"]: line["quantity"] for line in lines} == {"TW-S": 1, "TW-L": 1}


def test_shipping_uses_discounted_merchandise_total(seasonal):
    add(seasonal, "weekender", "WK-NAT")
    cart = seasonal.post("/api/cart/promotion", json={"code": "RESTOCK10"}).json()
    assert cart["subtotal"] == "80.00"
    assert cart["discount"] == "8.00"
    assert cart["shipping"] == "6.00"
    assert cart["total"] == "78.00"


def test_migrated_cart_can_be_read_and_extended(tmp_path):
    with TestClient(create_app(tmp_path / "migration.sqlite3", "migration"), raise_server_exceptions=False) as client:
        response = client.get("/api/cart")
        assert response.status_code == 200, response.text
        assert response.json()["lines"][0]["quantity"] == 2
        response = add(client, "towel", "TW-L")
        assert response.status_code == 200
        assert {line["sku"]: line["quantity"] for line in response.json()["lines"]} == {"TW-S": 2, "TW-L": 1}
