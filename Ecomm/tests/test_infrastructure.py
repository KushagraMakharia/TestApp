import json
import socket
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from Ecomm.api import create_app
from .test_store import ADDRESS, add


@contextmanager
def warehouse(status):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps({"status": "reserved"} if status == 200 else {"detail": "Warehouse unavailable"}).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/v1/reservations", requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


@pytest.mark.parametrize("profile,error_type,message", [
    ("db-schema", "OperationalError", "no such table: orders"),
    ("db-types", "IntegrityError", "datatype mismatch"),
])
def test_database_failures_report_and_rollback(tmp_path, monkeypatch, profile, error_type, message):
    reports = []

    async def capture(*args):
        reports.append(args)

    monkeypatch.setattr("Ecomm.api.report", capture)
    database = tmp_path / f"{profile}.sqlite3"
    with TestClient(create_app(database, profile), raise_server_exceptions=False) as client:
        assert client.get("/").status_code == 200
        assert add(client).status_code == 200
        response = client.post("/api/orders", json=ADDRESS)
        assert response.status_code == 500
        assert message not in response.text
        assert reports[0][0] == error_type
        assert message in reports[0][1]
        assert reports[0][4] == "/api/orders"
        assert client.get("/api/cart").json()["lines"][0]["quantity"] == 1
        bag = next(p for p in client.get("/api/products").json()["products"] if p["id"] == "weekender")
        assert bag["variants"][0]["stock"] == 24
        cookies = dict(client.cookies)
    # Restart must not silently replace a deployed schema or wipe a saved cart.
    with TestClient(create_app(database, profile), raise_server_exceptions=False) as client:
        client.cookies.update(cookies)
        assert client.post("/api/orders", json=ADDRESS).status_code == 500
        assert message in reports[-1][1]


@pytest.mark.parametrize("mode,error_type", [("offline", "ConnectError"), ("unavailable", "HTTPStatusError")])
def test_warehouse_failures_report_and_keep_bag(tmp_path, monkeypatch, mode, error_type):
    from contextlib import ExitStack
    reports = []

    async def capture(*args):
        reports.append(args)

    monkeypatch.setattr("Ecomm.api.report", capture)
    with ExitStack() as stack:
        if mode == "offline":
            # Hold a bound but non-listening port so another process cannot claim it.
            sock = stack.enter_context(socket.socket())
            sock.bind(("127.0.0.1", 0))
            endpoint = f"http://127.0.0.1:{sock.getsockname()[1]}/v1/reservations"
        else:
            endpoint, _ = stack.enter_context(warehouse(503))
        app = create_app(tmp_path / "shop.sqlite3", "service-unavailable", fulfillment_url=endpoint)
        client = stack.enter_context(TestClient(app, raise_server_exceptions=False))
        assert add(client).status_code == 200
        response = client.post("/api/orders", json=ADDRESS)
        assert response.status_code == 500
        assert response.json()["reference"] == reports[0][3]
        assert reports[0][0] in (("ConnectError", "ConnectTimeout") if mode == "offline" else (error_type,))
        assert "fulfillment.py" in reports[0][2]
        assert client.get("/api/cart").json()["lines"][0]["quantity"] == 1
        with app.state.repository.connection() as db:
            assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 0
            assert db.execute("SELECT available FROM inventory WHERE sku='WK-NAT'").fetchone()[0] == 24


def test_warehouse_override_allows_checkout_and_retry(tmp_path):
    with warehouse(200) as (endpoint, requests):
        with TestClient(create_app(tmp_path / "shop.sqlite3", "service-unavailable", fulfillment_url=endpoint)) as client:
            add(client)
            first = client.post("/api/orders", json=ADDRESS)
            second = client.post("/api/orders", json=ADDRESS)
            assert first.status_code == second.status_code == 201
            assert first.json()["id"] == second.json()["id"]
            assert len(requests) == 1
            assert requests[0]["lines"][0]["sku"] == "WK-NAT"
            assert requests[0]["destination"]["postal_code"] == "97201"


def test_warehouse_sandbox_readiness(monkeypatch):
    from Ecomm.fulfillment_service import app
    with TestClient(app) as client:
        payload = {"request_key": "sample-request", "lines": [{"sku": "WK-NAT", "quantity": 1}], "destination": {"postal_code": "97201"}}
        monkeypatch.setenv("WAREHOUSE_ACCEPTING_ORDERS", "true")
        assert client.post("/v1/reservations", json=payload).status_code == 200
        monkeypatch.setenv("WAREHOUSE_ACCEPTING_ORDERS", "false")
        assert client.post("/v1/reservations", json=payload).status_code == 503
