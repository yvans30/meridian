from contextlib import contextmanager
from datetime import date

import psycopg
import pytest
from fastapi.testclient import TestClient
from helpers import add_stock

from meridian.api.app import app, get_conn, get_today, get_tracker
from meridian.prices.service import UnknownTicker, UnsupportedAsset
from meridian.tracking import SourceUnavailable


class FakeTracker:
    def __init__(self, conn, fundamentals_code=0):
        self.conn, self.fundamentals_code, self.priced, self.loaded = conn, fundamentals_code, [], []

    def add_prices(self, conn, ticker):
        self.priced.append(ticker)
        if ticker == "NOPE":
            raise UnknownTicker(ticker)
        if ticker == "DOWN":
            raise SourceUnavailable("massive")
        if ticker == "EMPTY":
            conn.execute("insert into assets (ticker, name, asset_type) values ('EMPTY', 'EMPTY', 'STOCK')")
            return
        if ticker == "US10Y":
            raise UnsupportedAsset("US10Y is not a stock or ETF")
        if conn.execute("select 1 from assets where ticker = %s", [ticker]).fetchone() is None:
            add_stock(conn, ticker, {"2025-12-15": ("10", "1")})
            if ticker == "ZZF":
                conn.execute("update assets set asset_type = 'ETF' where ticker = 'ZZF'")

    @contextmanager
    def connection(self):
        yield self.conn

    def ingest_fundamentals(self, conn, ticker):
        self.loaded.append(ticker)
        return self.fundamentals_code


@pytest.fixture
def tracker(conn):
    return FakeTracker(conn)


@pytest.fixture
def client(conn, tracker):
    app.dependency_overrides = {get_conn: lambda: conn, get_today: lambda: date(2025, 12, 16),
                                get_tracker: lambda: tracker}
    yield TestClient(app)
    app.dependency_overrides = {}


def tickers(client):
    return [asset["ticker"] for asset in client.get("/assets").json()]


def test_tracking_a_stock_loads_its_prices_then_its_filings_in_the_background(client, tracker, market):
    response = client.post("/assets", json={"ticker": "zzn"})
    assert response.status_code == 201
    assert (response.json()["asset"]["ticker"], response.json()["fundamentals"]) == ("ZZN", "pending")
    assert "ZZN" in tickers(client)
    assert tracker.loaded == ["ZZN"]
    assert client.get("/assets/ZZN/sync").json() == {"fundamentals": "done"}


def test_tracking_a_stock_already_tracked_answers_200(client, market):
    assert client.post("/assets", json={"ticker": "ZZA"}).status_code == 200


def test_a_fund_has_no_filings_to_load(client, tracker, market):
    assert client.post("/assets", json={"ticker": "ZZF"}).json()["fundamentals"] == "none"
    assert tracker.loaded == []


def test_failed_filings_are_reported_without_undoing_the_tracking(conn, market):
    tracker = FakeTracker(conn, fundamentals_code=1)
    app.dependency_overrides = {get_conn: lambda: conn, get_tracker: lambda: tracker}
    try:
        client = TestClient(app)
        assert client.post("/assets", json={"ticker": "ZZN"}).status_code == 201
        assert client.get("/assets/ZZN/sync").json() == {"fundamentals": "failed"}
        assert "ZZN" in tickers(client)
    finally:
        app.dependency_overrides = {}


@pytest.mark.parametrize("ticker, status, code, params", [
    ("NOPE", 404, "unknown_ticker", {"ticker": "NOPE"}),
    ("DOWN", 503, "source_unavailable", {"source": "massive"}),
    ("zz n!", 422, "invalid_parameter", {"name": "ticker"}),
])
def test_a_refused_ticker_says_why(client, market, ticker, status, code, params):
    response = client.post("/assets", json={"ticker": ticker})
    assert (response.status_code, response.json()["code"], response.json()["params"]) == (status, code, params)


def test_a_page_of_another_site_cannot_track_or_untrack(client, market):
    evil = {"Origin": "http://evil.example"}
    assert client.post("/assets", json={"ticker": "ZZN"}, headers=evil).json()["code"] == "forbidden_origin"
    assert client.delete("/assets/ZZA", headers=evil).status_code == 403
    local = {"Origin": "http://localhost:4200"}
    assert client.post("/assets", json={"ticker": "ZZN"}, headers=local).status_code == 201


def test_untracking_hides_the_stock_and_keeps_its_data(client, conn, tracker, market):
    assert client.delete("/assets/zza").status_code == 204
    assert "ZZA" not in tickers(client)
    assert client.get("/assets/ZZA/matrix").json()["code"] == "asset_untracked"
    assert conn.execute("select count(*) from prices p join assets a on a.id = p.asset_id "
                        "where a.ticker = 'ZZA'").fetchone()[0] == 5
    assert client.post("/assets", json={"ticker": "ZZA"}).status_code == 201
    assert "ZZA" in tickers(client) and tracker.priced == ["ZZA"]


@pytest.mark.parametrize("ticker, status, code", [("SPY", 409, "asset_protected"), ("NOPE", 404, "not_tracked")])
def test_untracking_refuses_the_benchmark_and_an_unknown_stock(client, market, ticker, status, code):
    response = client.delete(f"/assets/{ticker}")
    assert (response.status_code, response.json()["code"]) == (status, code)


def test_a_second_tracking_waits_for_the_first(client, migrated_dsn, market):
    with psycopg.connect(migrated_dsn) as other:
        other.execute("select pg_advisory_lock(hashtext('meridian-tracking'))")
        response = client.post("/assets", json={"ticker": "ZZN"})
        other.execute("select pg_advisory_unlock(hashtext('meridian-tracking'))")
    assert (response.status_code, response.json()["code"]) == (409, "sync_in_progress")


def test_another_host_can_be_allowed_for_writes(client, market, monkeypatch):
    monkeypatch.setenv("MERIDIAN_ALLOWED_HOSTS", "meridian.lan, other.lan")
    headers = {"Origin": "http://meridian.lan:8080"}
    assert client.post("/assets", json={"ticker": "ZZN"}, headers=headers).status_code == 201


def test_filings_left_pending_for_long_are_reported_as_failed(client, conn, market):
    client.post("/assets", json={"ticker": "ZZF"})
    add_stock(conn, "ZZP", {"2025-12-15": ("10", "1")})
    conn.execute("insert into asset_sync (asset_id, fundamentals, updated_at) "
                 "select id, 'pending', now() - interval '1 hour' from assets where ticker = 'ZZP'")
    assert client.get("/assets/ZZP/sync").json() == {"fundamentals": "failed"}


@pytest.mark.parametrize("ticker", ["EMPTY", "US10Y"])
def test_a_ticker_without_prices_or_not_a_stock_is_refused_and_left_untracked(client, conn, market, ticker):
    conn.execute("insert into assets (ticker, name, asset_type) values ('US10Y', 'US10Y', 'RATE') "
                 "on conflict do nothing")
    response = client.post("/assets", json={"ticker": ticker})
    assert (response.status_code, response.json()["code"]) == (404, "unknown_ticker")
    assert ticker not in tickers(client)
