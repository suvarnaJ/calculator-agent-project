"""API tests for every calculator endpoint using FastAPI TestClient."""

import pytest
from fastapi.testclient import TestClient

from app.history import HISTORY_LIMIT, history_store
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_history():
    """Start each test with an empty history."""
    history_store.clear()
    yield
    history_store.clear()


class TestHealth:
    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestBinaryEndpoints:
    @pytest.mark.parametrize(
        "path, a, b, expected",
        [
            ("/add", 2, 3, 5),
            ("/add", -2.5, 0.5, -2.0),
            ("/subtract", 10, 4, 6),
            ("/subtract", -3, -7, 4),
            ("/multiply", 6, 7, 42),
            ("/multiply", -2, 3.5, -7.0),
            ("/divide", 10, 4, 2.5),
            ("/divide", -9, 3, -3.0),
            ("/power", 2, 10, 1024),
            ("/power", 9, 0.5, 3.0),
        ],
    )
    def test_calculations(self, path, a, b, expected):
        response = client.post(path, json={"a": a, "b": b})
        assert response.status_code == 200
        assert response.json()["result"] == pytest.approx(expected)

    def test_division_by_zero_returns_400(self):
        response = client.post("/divide", json={"a": 5, "b": 0})
        assert response.status_code == 400
        assert "zero" in response.json()["detail"].lower()

    def test_division_by_zero_float(self):
        response = client.post("/divide", json={"a": 5, "b": 0.0})
        assert response.status_code == 400

    @pytest.mark.parametrize(
        "path", ["/add", "/subtract", "/multiply", "/divide", "/power"]
    )
    def test_string_numbers_rejected(self, path):
        response = client.post(path, json={"a": "1", "b": 2})
        assert response.status_code == 422

    @pytest.mark.parametrize(
        "path", ["/add", "/subtract", "/multiply", "/divide", "/power"]
    )
    def test_missing_field_rejected(self, path):
        response = client.post(path, json={"a": 1})
        assert response.status_code == 422

    @pytest.mark.parametrize(
        "path", ["/add", "/subtract", "/multiply", "/divide", "/power"]
    )
    def test_non_numeric_string_rejected(self, path):
        response = client.post(path, json={"a": "abc", "b": 2})
        assert response.status_code == 422

    def test_null_value_rejected(self):
        response = client.post("/add", json={"a": None, "b": 2})
        assert response.status_code == 422

    def test_power_overflow_rejected(self):
        response = client.post("/power", json={"a": 1e300, "b": 1e300})
        assert response.status_code == 400


class TestCalculate:
    @pytest.mark.parametrize(
        "expression, expected",
        [
            ("2 + 3", 5),
            ("2 + 3 * 4", 14),  # precedence
            ("(2 + 3) * 4", 20),  # parentheses
            ("10 / 4", 2.5),
            ("2 ** 8", 256),
            ("(-5) + 3", -2),
            ("(-2.5) * 4", -10.0),
            ("((1 + 2) * 3) - 4", 5),
        ],
    )
    def test_valid_expressions(self, expression, expected):
        response = client.post("/calculate", json={"expression": expression})
        assert response.status_code == 200
        assert response.json()["result"] == pytest.approx(expected)

    @pytest.mark.parametrize(
        "expression",
        [
            "",
            "2 +",
            "(2 + 3",
            "abc",
            "2 % 3",
            "2 ^ 3",
            "1 + 2 3",
        ],
    )
    def test_invalid_expressions_rejected(self, expression):
        response = client.post("/calculate", json={"expression": expression})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_expression_division_by_zero(self):
        response = client.post("/calculate", json={"expression": "1 / (2 - 2)"})
        assert response.status_code == 400
        assert "zero" in response.json()["detail"].lower()

    def test_non_string_expression_rejected(self):
        response = client.post("/calculate", json={"expression": 42})
        assert response.status_code == 422

    def test_missing_expression_rejected(self):
        response = client.post("/calculate", json={})
        assert response.status_code == 422


class TestHistory:
    def test_empty_history(self):
        response = client.get("/history")
        assert response.status_code == 200
        assert response.json() == {"history": []}

    def test_newest_first(self):
        client.post("/add", json={"a": 1, "b": 2})
        client.post("/multiply", json={"a": 3, "b": 4})
        entries = client.get("/history").json()["history"]
        assert [e["operation"] for e in entries] == ["multiply", "add"]

    def test_failed_calculations_not_recorded(self):
        client.post("/divide", json={"a": 1, "b": 0})
        client.post("/calculate", json={"expression": "bogus"})
        entries = client.get("/history").json()["history"]
        assert entries == []

    def test_history_limit_of_20(self):
        for i in range(25):
            client.post("/add", json={"a": i, "b": 0})
        entries = client.get("/history").json()["history"]
        assert len(entries) == HISTORY_LIMIT == 20
        # newest first: last recorded (a=24) comes first
        assert entries[0]["result"] == 24
        assert entries[-1]["result"] == 5

    def test_calculate_recorded_with_expression(self):
        client.post("/calculate", json={"expression": "2 + 3 * 4"})
        entry = client.get("/history").json()["history"][0]
        assert entry["operation"] == "calculate"
        assert entry["expression"] == "2 + 3 * 4"
        assert entry["result"] == 14
        assert "timestamp" in entry


class TestFrontend:
    def test_index_served(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "Calculator" in response.text

    def test_static_assets_served(self):
        assert client.get("/static/style.css").status_code == 200
        assert client.get("/static/script.js").status_code == 200