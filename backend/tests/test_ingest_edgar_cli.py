import json
from pathlib import Path

import httpx

from meridian.ingest_edgar import main, run
from meridian.providers.edgar import EdgarClient
from meridian.repositories.postgres import PostgresCompanyRepository

NFLX = json.loads((Path(__file__).parent / "fixtures" / "edgar_nflx.json").read_text())
AGENT = "Test agent test@example.invalid"
INDEX = {"0": {"cik_str": 1065280, "ticker": "NFLX", "title": "NETFLIX INC"}}


def edgar(facts=NFLX, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request.url.path)
        if request.url.path.endswith("company_tickers.json"):
            return httpx.Response(200, json=INDEX)
        if request.url.path.startswith("/submissions"):
            return httpx.Response(200, json={"fiscalYearEnd": "1231"})
        return httpx.Response(200, json=facts)

    return EdgarClient(AGENT, httpx.Client(transport=httpx.MockTransport(handler)))


def add_asset(conn, ticker="NFLX"):
    return conn.execute("insert into assets (ticker, name, asset_type) values (%s, %s, 'STOCK') returning id",
                        [ticker, ticker]).fetchone()[0]


def test_the_company_repository_round_trips_and_overwrites(conn):
    first, second = add_asset(conn, "GOOG"), add_asset(conn, "GOOGL")
    companies = PostgresCompanyRepository(conn)
    assert companies.cik("GOOG") is None
    companies.save_cik("GOOG", 1652044)
    companies.save_cik("GOOGL", 1652044)
    assert (companies.cik("GOOG"), companies.cik("GOOGL")) == (1652044, 1652044)
    companies.save_fiscal_year_end("GOOG", "1231")
    companies.save_fiscal_year_end("GOOG", "0928")
    assert conn.execute("select fiscal_year_end from asset_fiscal_calendar where asset_id = %s", [first]).fetchone() \
        == ("0928",)
    assert second != first


def test_the_first_run_inserts_and_the_second_inserts_nothing(conn, capsys):
    add_asset(conn)
    assert run(conn, "NFLX", edgar()) == 0
    first = capsys.readouterr()
    assert run(conn, "NFLX", edgar()) == 0
    second = capsys.readouterr()
    assert " 0 inserted" not in first.out and " 0 inserted" in second.out
    assert PostgresCompanyRepository(conn).cik("NFLX") == 1065280
    assert AGENT not in first.out + first.err + second.out + second.err


def test_the_cik_is_read_from_the_database_the_second_time(conn):
    add_asset(conn)
    seen = []
    run(conn, "NFLX", edgar(seen=seen))
    seen.clear()
    run(conn, "NFLX", edgar(seen=seen))
    assert "/files/company_tickers.json" not in seen


def test_a_missing_metric_is_reported_on_stderr(conn, capsys):
    add_asset(conn, "XOM")
    INDEX_XOM = {"0": {"cik_str": 34088, "ticker": "XOM", "title": "EXXON"}}
    facts = {"facts": {"us-gaap": {k: v for k, v in NFLX["facts"]["us-gaap"].items() if k != "OperatingIncomeLoss"}}}

    def handler(request):
        if request.url.path.endswith("company_tickers.json"):
            return httpx.Response(200, json=INDEX_XOM)
        return httpx.Response(200, json={"fiscalYearEnd": "1231"} if "submissions" in request.url.path else facts)

    run(conn, "XOM", EdgarClient(AGENT, httpx.Client(transport=httpx.MockTransport(handler))))
    assert "warning: OPERATING_INCOME missing for XOM" in capsys.readouterr().err


def test_an_unknown_asset_and_an_unlisted_ticker_fail_cleanly(conn, capsys):
    assert run(conn, "NOPE", edgar()) == 1
    assert "run python -m meridian.market add NOPE" in capsys.readouterr().err
    add_asset(conn, "ZZZZ")
    assert run(conn, "ZZZZ", edgar()) == 1
    assert "not in the SEC ticker file" in capsys.readouterr().err


def test_main_needs_both_environment_variables(monkeypatch, capsys):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    assert main(["NFLX"]) == 2
    assert "missing environment variable: SEC_USER_AGENT" in capsys.readouterr().err
