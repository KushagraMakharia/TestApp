import pytest
from fastapi.testclient import TestClient
from Ecomm.api import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "shop.sqlite3", "everyday")) as client:
        yield client
