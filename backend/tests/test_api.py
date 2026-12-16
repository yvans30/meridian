import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from meridian.api.app import app, get_conn, get_today


@pytest.fixture
def client(conn):
    app.dependency_overrides = {get_conn: lambda: conn, get_today: lambda: date(2025, 12, 16)}
    yield TestClient(app)
    app.dependency_overrides = {}


def test_assets_lists_what_has_prices(client, market):
    assert client.get("/assets").json() == [
        {"ticker": ticker, "name": ticker, "type": "STOCK", "currency": None, "first_session": first,
         "last_session": "2025-11-28"} for ticker, first in [("SPY", "2025-10-31"), ("ZZA", "2025-10-30")]]


def test_no_asset_is_an_empty_list(client):
    assert client.get("/assets").json() == []


def test_the_matrix_comes_by_rows_with_numbers(client, market):
    body = client.get("/assets/zza/matrix?periods=1&until=2025-11-30").json()
    assert body["asset"] == {"ticker": "ZZA", "name": "ZZA", "currency": None} and body["granularity"] == "month"
    assert body["periods"] == [{"start": "2025-11-01", "end": "2025-11-30", "partial": False}]
    assert [(r["key"], r["unit"], r["values"]) for r in body["rows"]] == [
        ("close", "usd", [120.0]), ("return", "percent", [20.0]), ("spread", "points", [18.0]),
        ("volume", "shares", [6000.0]), ("fed_funds", "percent", [3.88]), ("us10y", "percent", [4.02]),
        ("inflation", "percent", [3.0]), ("unemployment", "percent", [None])]
    assert body["rows"][0]["label"] == "Clôture ajustée" and len(body["warnings"]) == 1


def test_the_summary_of_a_range(client, market):
    body = client.get("/assets/ZZA/summary?from=2025-11-01&to=2025-11-30").json()
    assert (body["from"], body["to"], body["partial"]) == ("2025-11-01", "2025-11-30", False)
    assert (body["return"], body["benchmark_return"], body["spread"]) == (20.0, 2.0, 18.0)
    assert body["asset"]["ticker"] == "ZZA"
    assert body["macro"][1] == {"key": "us10y", "label": "Taux 10 ans %", "unit": "percent", "before": 4.1,
                                "after": 4.02}


@pytest.mark.parametrize("url, status, text", [
    ("/assets/NOPE/matrix", 404, "market add NOPE"),
    ("/assets/NOPE/summary?from=2025-11-01&to=2025-11-30", 404, "market add NOPE"),
    ("/assets/ZZA/matrix?until=2020-01-01", 404, "2020-01-01"),
    ("/assets/ZZA/matrix?periods=0", 422, "periods"),
    ("/assets/ZZA/matrix?periods=99999999999999999999", 422, "periods"),
    ("/assets/ZZA/matrix?granularity=decade", 422, "granularity"),
    ("/assets/ZZA/matrix?until=novembre", 422, "until"),
    ("/assets/ZZA/summary?from=2025-11-30&to=2025-11-01", 422, "from"),
    ("/assets/ZZA/summary?to=2025-11-01", 422, "from"),
    ("/assets/ZZA/summary?from=2025-11-29&to=2025-11-29", 404, "2025-11-29"),
    ("/nothing", 404, "Not Found")])
def test_errors_are_a_sentence(client, zza, url, status, text):
    response = client.get(url)
    assert response.status_code == status and text in response.json()["detail"]


def test_an_unreachable_database_is_a_503_without_its_address(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:hunter2@127.0.0.1:1/x?connect_timeout=2")
    response = TestClient(app).get("/assets")
    assert (response.status_code, response.json()) == (503, {"detail": "database unavailable"})


def test_the_contract_is_the_committed_one():
    committed = Path(__file__).resolve().parents[2] / "docs" / "api" / "openapi.json"
    assert app.openapi() == json.loads(committed.read_text())
