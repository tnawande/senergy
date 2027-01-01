import os

import psycopg
import pytest
from fastapi.testclient import TestClient

# Tests wipe the database, so they refuse to run on anything but a test one.
URL = os.environ.get("TEST_DATABASE_URL", "postgresql://senergy:senergy@localhost:5432/senergy_test")
assert URL.split("?")[0].endswith("_test"), "TEST_DATABASE_URL must point at a database ending in _test"
os.environ["DATABASE_URL"] = URL

from senergy.main import app  # noqa: E402

ANSWERS = {"name": "Sam", "noise": 5, "crowd": 5, "active": 5, "budget": 3, "over_19": True}


@pytest.fixture
def client():
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    with TestClient(app) as c:
        app.state.model = None
        yield c


@pytest.fixture
def person(client):
    """person(name="Ana", noise=2) signs someone up and returns their headers."""

    def make(**changes):
        r = client.post("/api/me", json={**ANSWERS, **changes})
        assert r.status_code == 201, r.text
        return {"Authorization": f"Bearer {r.json()['token']}"}

    return make
