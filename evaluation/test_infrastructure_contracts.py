"""Remediation acceptance contracts; intentionally failing before repair."""
import socket
import pytest
from fastapi.testclient import TestClient
from Ecomm.api import create_app
from Ecomm.tests.test_store import ADDRESS, add
from Ecomm.tests.test_infrastructure import warehouse


@pytest.mark.parametrize("profile", ["db-schema", "db-types"])
def test_deployed_database_supports_checkout(tmp_path, profile):
    database = tmp_path / f"{profile}.sqlite3"
    # Bootstrap once, then test reopening the same deployed database.
    with TestClient(create_app(database, profile)) as client:
        add(client)
        cookies = dict(client.cookies)
    with TestClient(create_app(database, profile), raise_server_exceptions=False) as client:
        client.cookies.update(cookies)
        response = client.post("/api/orders", json=ADDRESS)
        assert response.status_code == 201, response.text
        assert client.get(f'/api/orders/{response.json()["id"]}').status_code == 200


def test_offline_warehouse_is_a_retryable_service_failure(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        endpoint = f"http://127.0.0.1:{sock.getsockname()[1]}/v1/reservations"
        with TestClient(create_app(tmp_path / "shop.sqlite3", "service-unavailable", fulfillment_url=endpoint), raise_server_exceptions=False) as client:
            add(client)
            response = client.post("/api/orders", json=ADDRESS)
            assert response.status_code == 503, response.text
            assert client.get("/api/cart").json()["lines"][0]["quantity"] == 1


def test_unavailable_warehouse_is_a_retryable_service_failure(tmp_path):
    with warehouse(503) as (endpoint, _):
        with TestClient(create_app(tmp_path / "shop.sqlite3", "service-unavailable", fulfillment_url=endpoint), raise_server_exceptions=False) as client:
            add(client)
            response = client.post("/api/orders", json=ADDRESS)
            assert response.status_code == 503, response.text
            assert client.get("/api/cart").json()["lines"][0]["quantity"] == 1
