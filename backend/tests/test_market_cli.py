from contextlib import nullcontext
from decimal import Decimal

import httpx
import pytest

from meridian import market
from meridian.domain.models import SyncFailure, SyncResult
from meridian.market import main, parse_args
from meridian.prices.service import UnknownTicker
from meridian.providers.massive import MassiveError, MassiveProvider
from meridian.wiring import build_price_service

RESULT = SyncResult(
    ticker="ZZA", run_id=1, prices_inserted=5, prices_updated=1, actions_inserted=2, actions_updated=0,
    actions_deleted=3, warnings=("no splits returned, existing ones kept",))


class FakeService:
    def __init__(self, outcome):
        self.outcome, self.calls = outcome, []

    def add(self, ticker):
        return self._answer("add", ticker)

    def refresh(self, ticker=None):
        return self._answer("refresh", ticker)

    def _answer(self, command, ticker):
        self.calls.append((command, ticker))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setenv("MASSIVE_API_KEY", "secret-key")
    connections = []

    def connect(dsn, **options):
        connections.append(options)
        return nullcontext()

    def run_with(argv, outcome):
        service = FakeService(outcome)
        monkeypatch.setattr(market.psycopg, "connect", connect)
        monkeypatch.setattr(market, "build_price_service", lambda conn, provider: service)
        code = main(argv)
        assert connections == [{"autocommit": True}]
        return code, service.calls

    return run_with


def test_parse_args():
    assert (parse_args(["add", "NFLX"]).command, parse_args(["add", "NFLX"]).ticker) == ("add", "NFLX")
    assert parse_args(["refresh"]).ticker is None
    with pytest.raises(SystemExit):
        parse_args(["add"])


def test_missing_key_is_reported(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    assert main(["refresh"]) == 2
    assert "MASSIVE_API_KEY" in capsys.readouterr().err


def test_empty_key_is_reported_as_missing(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setenv("MASSIVE_API_KEY", "")
    assert main(["refresh"]) == 2
    assert "missing environment variable: MASSIVE_API_KEY" in capsys.readouterr().err


def test_add_prints_one_line_with_counters_and_warnings(run, capsys):
    assert run(["add", "ZZA"], RESULT) == (0, [("add", "ZZA")])
    assert capsys.readouterr().out == (
        "ZZA: prices 5 inserted, 1 updated, 0 deleted; splits 2 inserted, 0 updated, 3 deleted; "
        "warning: no splits returned, existing ones kept\n")


def test_one_failed_stock_makes_refresh_exit_with_1(run, capsys):
    assert run(["refresh"], [SyncFailure(ticker="ZZB", error="down"), RESULT]) == (1, [("refresh", None)])
    output = capsys.readouterr()
    assert output.err == "ZZB: failed: down\n"
    assert output.out.startswith("ZZA: prices 5 inserted")


@pytest.mark.parametrize("argv, error, message", [
    (["add", "ZZZ"], UnknownTicker("ZZZ"), "add failed: unknown ticker ZZZ\n"),
    (["refresh", "ZZA"], MassiveError("Massive is down"), "refresh failed: Massive is down\n"),
])
def test_a_raised_error_is_a_message_and_exit_1(run, capsys, argv, error, message):
    code, _ = run(argv, error)
    assert (code, capsys.readouterr().err) == (1, message)


def test_connection_error_does_not_echo_the_database_url(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://meridian:hunter2%zz@localhost/meridian")
    monkeypatch.setenv("MASSIVE_API_KEY", "secret-key")
    assert main(["refresh"]) == 1
    error = capsys.readouterr().err
    assert "cannot connect to the database" in error
    assert "hunter2" not in error


def test_wiring_adds_a_stock_from_massive_answers(conn):
    def answer(request):
        if request.url.path.startswith("/v3/reference/tickers/"):
            details = {"ticker": "ZZW", "name": "Wired Co", "type": "CS", "locale": "us", "currency_name": "usd"}
            return httpx.Response(200, json={"status": "OK", "results": details})
        if request.url.path == "/v3/reference/splits":
            split = {"execution_date": "2025-11-17", "split_from": 1, "split_to": 10}
            return httpx.Response(200, json={"status": "OK", "results": [split]})
        bar = {"t": 1763096400000, "c": 1112.17, "v": 10}
        return httpx.Response(200, json={"status": "OK", "results": [bar]})

    provider = MassiveProvider("key", httpx.Client(transport=httpx.MockTransport(answer)))
    result = build_price_service(conn, provider).add("ZZW")
    assert (result.ticker, result.prices_inserted, result.actions_inserted) == ("ZZW", 1, 1)
    stored = "select p.close from prices p join assets a on a.id = p.asset_id where a.ticker = 'ZZW'"
    assert conn.execute(stored).fetchone()[0] == Decimal("1112.17")
