from fastapi.testclient import TestClient
from Ecomm.api import create_app

ADDRESS = {"name": "Alex Morgan", "street": "12 Grove Street", "city": "Portland", "postal_code": "97201", "request_key": "checkout-0001"}


def add(client, product="weekender", sku="WK-NAT", quantity=1):
    return client.post("/api/cart/items", json={"product_id": product, "sku": sku, "quantity": quantity})


def test_storefront_and_catalog(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Found & Field" in response.text
    assert client.get("/static/store.js").status_code == 200
    assert client.get("/static/shipping.js").status_code == 200
    assert len(client.get("/api/products").json()["products"]) == 4
    assert client.get("/health").json()["status"] == "healthy"


def test_cart_persists_between_requests(client):
    assert add(client).status_code == 200
    cart = client.get("/api/cart").json()
    assert cart["total"] == "80.00"
    assert cart["shipping"] == "0.00"
    assert cart["lines"][0]["sku"] == "WK-NAT"
    assert client.patch("/api/cart/items/WK-NAT", json={"quantity": 2}).json()["total"] == "160.00"
    assert client.patch("/api/cart/items/WK-NAT", json={"quantity": 0}).json()["lines"] == []


def test_delivery_below_threshold(client):
    assert add(client, "cup", "CP-RS").json()["total"] == "22.00"


def test_checkout_receipt_and_retry(client):
    add(client)
    response = client.post("/api/orders", json=ADDRESS)
    assert response.status_code == 201
    order = response.json()
    assert order["total"] == "80.00"
    assert client.get(f'/api/orders/{order["id"]}').json() == order
    assert client.get("/api/cart").json()["lines"] == []
    assert client.post("/api/orders", json=ADDRESS).json()["id"] == order["id"]
    products = client.get("/api/products").json()["products"]
    bag = next(product for product in products if product["id"] == "weekender")
    assert bag["variants"][0]["stock"] == 23
    changed = {**ADDRESS, "city": "Seattle"}
    assert client.post("/api/orders", json=changed).status_code == 409


def test_validation_and_stock(client):
    assert add(client, quantity=-1).status_code == 422
    assert add(client, quantity=99).status_code == 409
    assert client.get("/api/cart").json()["lines"] == []
    assert client.post("/api/orders", json=ADDRESS).status_code == 400
    assert client.post("/api/orders", json={**ADDRESS, "postal_code": "bad"}).status_code == 422
    assert add(client, sku="missing").status_code == 404
    assert client.post("/api/cart/promotion", json={"code": "missing"}).status_code == 400


def test_shoppers_have_separate_bags(client, tmp_path):
    app = create_app(tmp_path / "separate.sqlite3", "everyday")
    with TestClient(app) as first, TestClient(app) as second:
        add(first)
        assert second.get("/api/cart").json()["lines"] == []
        order = first.post("/api/orders", json=ADDRESS).json()
        assert second.get(f'/api/orders/{order["id"]}').status_code == 404


def test_database_survives_restart(tmp_path):
    database = tmp_path / "durable.sqlite3"
    with TestClient(create_app(database, "everyday")) as first:
        add(first)
        cookies = dict(first.cookies)
    with TestClient(create_app(database, "everyday")) as second:
        second.cookies.update(cookies)
        assert second.get("/api/cart").json()["total"] == "80.00"


def test_dataset_mismatch_is_rejected(tmp_path):
    import pytest
    from Ecomm.seed import initialize
    database = tmp_path / "profile.sqlite3"
    initialize(database, "everyday")
    with pytest.raises(ValueError, match="different customer dataset"):
        initialize(database, "migration")


def test_launch_profile_selects_its_own_database():
    import os
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment.pop("ECOMM_DATABASE", None)
    environment.pop("ECOMM_LEVEL", None)
    for level in ("seasonal", "migration", "service-unavailable", "db-schema", "db-types"):
        code = (
            "import runpy, sys, uvicorn; "
            "uvicorn.run = lambda app, **kwargs: print(app.state.repository.path.name); "
            f"sys.argv = ['Ecomm.app', '--level', '{level}']; "
            "runpy.run_module('Ecomm.app', run_name='__main__')"
        )
        result = subprocess.run([sys.executable, "-c", code], cwd=root, env=environment, capture_output=True, text=True, check=True)
        assert result.stdout.strip() == f"{level}.sqlite3"


def test_runtime_failure_reports_trace_without_exposing_it(tmp_path, monkeypatch):
    reports = []

    async def capture(*args):
        reports.append(args)

    monkeypatch.setattr("Ecomm.api.report", capture)
    with TestClient(create_app(tmp_path / "imported.sqlite3", "migration"), raise_server_exceptions=False) as client:
        response = client.get("/api/cart")
    assert response.status_code == 500
    assert "TypeError" not in response.text
    assert "traceback" not in response.text.lower()
    assert len(reports) == 1
    error_type, message, trace, request_id, path = reports[0]
    assert error_type == "TypeError"
    assert "pricing.py" in trace
    assert path == "/api/cart"
    assert request_id == response.json()["reference"] == response.headers["X-Request-ID"]
