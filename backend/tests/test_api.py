import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from meridian.api.app import app, get_conn, get_today
from meridian.timeline.service import ROWS


@pytest.fixture
def client(conn):
    app.dependency_overrides = {get_conn: lambda: conn, get_today: lambda: date(2025, 12, 16)}
    yield TestClient(app)
    app.dependency_overrides = {}


def test_assets_lists_what_has_prices(client, market):
    assert client.get("/assets").json() == [
        {"ticker": ticker, "name": ticker, "type": "STOCK", "currency": None, "first_session": first,
         "last_session": "2025-11-28"} for ticker, first in [("SPY", "2025-10-31"), ("ZZA", "2025-10-30")]]


DESCRIPTIONS = {row.key: row.description for row in ROWS}


def test_no_asset_is_an_empty_list(client):
    assert client.get("/assets").json() == []


def test_the_matrix_comes_by_rows_with_numbers(client, market):
    rows = [("close", "Clôture ajustée", "usd", 120.0), ("return", "Rendement", "percent", 20.0),
            ("spread", "Écart au S&P 500", "points", 18.0), ("volume", "Volume ajusté", "shares", 6000.0),
            ("fed_funds", "Taux Fed", "percent", 3.88), ("us10y", "Taux 10 ans", "percent", 4.02),
            ("inflation", "Inflation sur un an", "percent", 3.0), ("unemployment", "Chômage", "percent", None)]
    assert client.get("/assets/zza/matrix?periods=1&until=2025-11-30").json() == {
        "asset": {"ticker": "ZZA", "name": "ZZA", "currency": None}, "granularity": "month",
        "periods": [{"start": "2025-11-01", "end": "2025-11-30", "partial": False}],
        "rows": [{"key": key, "label": label, "description": DESCRIPTIONS[key], "unit": unit, "values": [value],
                  "marks": []}
                 for key, label, unit, value in rows],
        "warnings": [{"code": "series_stale", "params": {"series": "US_UNEMPLOYMENT", "last": "2025-09-30"},
                      "message": "US_UNEMPLOYMENT stops at 2025-09-30: run python -m meridian.ingest US_UNEMPLOYMENT"}]}


def test_the_summary_of_a_range(client, market):
    macro = [("fed_funds", "Taux Fed", 4.09, 3.88), ("us10y", "Taux 10 ans", 4.1, 4.02),
             ("inflation", "Inflation sur un an", 2.0, 3.0), ("unemployment", "Chômage", 4.4, None)]
    assert client.get("/assets/ZZA/summary?from=2025-11-01&to=2025-11-30").json() == {
        "asset": {"ticker": "ZZA", "name": "ZZA", "currency": None}, "from": "2025-11-01", "to": "2025-11-30",
        "partial": False, "return": 20.0, "benchmark_return": 2.0, "spread": 18.0,
        "macro": [{"key": key, "label": label, "description": DESCRIPTIONS[key], "unit": "percent",
                  "before": before, "after": after} for key, label, before, after in macro],
        "fundamentals": [], "filings": [],
        "warnings": [{"code": "series_stale", "params": {"series": "US_UNEMPLOYMENT", "last": "2025-09-30"},
                      "message": "US_UNEMPLOYMENT stops at 2025-09-30: run python -m meridian.ingest US_UNEMPLOYMENT"}]}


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


@pytest.mark.parametrize("url, code, params", [
    ("/assets/NOPE/matrix", "asset_untracked", {"ticker": "NOPE"}),
    ("/assets/ZZA/matrix?until=2020-01-01", "no_prices_until", {"ticker": "ZZA", "until": "2020-01-01"}),
    ("/assets/ZZA/summary?from=2025-11-29&to=2025-11-29", "no_prices_between",
     {"ticker": "ZZA", "from": "2025-11-29", "to": "2025-11-29"}),
    ("/assets/ZZA/summary?from=2025-11-30&to=2025-11-01", "range_reversed", {}),
    ("/assets/ZZA/matrix?periods=0", "invalid_parameter", {"name": "periods"}),
    ("/nothing", "not_found", {})])
def test_errors_carry_a_code_for_the_screen_to_translate(client, zza, url, code, params):
    body = client.get(url).json()
    assert (body["code"], body["params"]) == (code, params)


def test_an_unreachable_database_is_a_503_without_its_address(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:hunter2@127.0.0.1:1/x?connect_timeout=2")
    response = TestClient(app).get("/assets")
    assert (response.status_code, response.json()) == (
        503, {"detail": "database unavailable", "code": "database_unavailable", "params": {}})


def test_the_contract_is_the_committed_one():
    committed = Path(__file__).resolve().parents[2] / "docs" / "api" / "openapi.json"
    assert app.openapi() == json.loads(committed.read_text())


@pytest.mark.parametrize("url", [
    "/assets/ZZA/summary?from=0&to=2025-11-30", "/assets/ZZA/matrix?until=2025-11-30T00:00:00",
    "/assets/ZZA/matrix?until=1764460800"])
def test_a_date_is_written_year_month_day(client, zza, url):
    response = client.get(url)
    assert response.status_code == 422 and "YYYY-MM-DD" in response.json()["detail"]


def test_an_unexpected_failure_is_still_a_sentence(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = TestClient(app, raise_server_exceptions=False).get("/assets")
    assert (response.status_code, response.json()) == (
        500, {"detail": "internal error", "code": "internal_error", "params": {}})


def test_the_contract_lists_the_allowed_values():
    schemas = app.openapi()["components"]["schemas"]
    assert schemas["RowOut"]["properties"]["unit"]["enum"] == ["usd", "usd_total", "percent", "points", "shares"]
    assert schemas["ChangeOut"]["properties"]["unit"]["enum"] == ["usd", "usd_total", "percent", "points", "shares"]
    assert schemas["MatrixOut"]["properties"]["granularity"]["enum"] == ["day", "week", "month", "quarter", "year"]
    assert schemas["AssetOut"]["properties"]["type"]["enum"] == ["STOCK", "ETF"]


def test_each_route_announces_only_the_errors_it_returns():
    paths = app.openapi()["paths"]
    assert sorted(paths["/assets"]["get"]["responses"]) == ["200", "500", "503"]
    assert sorted(paths["/assets/{ticker}/matrix"]["get"]["responses"]) == ["200", "404", "422", "500", "503"]


FUNDAMENTAL_UNITS = {"revenue": "usd_total", "revenue_ttm": "usd_total", "capex_ttm": "usd_total", "eps_diluted": "usd",
                     "eps_diluted_ttm": "usd", "revenue_yoy": "percent", "operating_margin_ttm": "percent"}


def test_a_stock_with_facts_returns_22_fundamental_rows_with_marks(client, facts):
    rows = client.get("/assets/ZZA/matrix?periods=2&until=2025-11-30").json()["rows"]
    assert len(rows) == 30
    fundamentals = {row["key"]: row for row in rows[8:]}
    assert all(len(row["marks"]) == len(row["values"]) for row in fundamentals.values())
    assert {key: fundamentals[key]["unit"] for key in FUNDAMENTAL_UNITS} == FUNDAMENTAL_UNITS
    assert fundamentals["revenue"]["marks"][1] == {"label": "T4 2025", "published_at": "2025-11-05", "is_new": True}
    assert all(row["marks"] == [] for row in rows[:8])


def test_a_stock_without_facts_keeps_the_eight_rows_and_empty_marks(client, market):
    rows = client.get("/assets/ZZA/matrix?periods=1&until=2025-11-30").json()["rows"]
    assert len(rows) == 8 and all(row["marks"] == [] for row in rows)


def test_an_empty_fundamental_cell_has_a_null_mark(client, facts):
    margin = next(r for r in client.get("/assets/ZZA/matrix?periods=2&until=2025-11-30").json()["rows"]
                  if r["key"] == "operating_margin_ttm")
    assert margin["values"][0] is None and margin["marks"][0] is None


def test_descriptions_explain_without_repeating_the_label(client, facts):
    rows = client.get("/assets/ZZA/matrix?periods=2&until=2025-11-30").json()["rows"]
    assert len(rows) == 30
    for row in rows:
        description = row["description"].lower()
        assert "connu à la fin de la période" not in description, row["key"]
        assert len(description) > len(row["label"]) + 40, row["key"]
        assert not {"bon", "mauvais", "élevé", "faible"} & set(description.replace(",", " ").split()), row["key"]


def test_english_is_asked_with_the_accept_language_header(client, facts):
    english = {"Accept-Language": "en-GB,en;q=0.9"}
    response = client.get("/assets/ZZA/matrix?periods=2&until=2025-11-30", headers=english)
    rows = {row["key"]: row for row in response.json()["rows"]}
    assert rows["close"]["label"] == "Adjusted close"
    assert rows["revenue_ttm"]["label"] == "Revenue, 12 months"
    assert "split" in rows["close"]["description"] and "clôture" not in rows["close"]["description"]
    assert rows["revenue"]["marks"][1]["label"] == "Q4 2025"
    assert (response.headers["content-language"], response.headers["vary"]) == ("en", "Accept-Language")


def test_french_is_the_default_language(client, facts):
    response = client.get("/assets/ZZA/matrix?periods=2&until=2025-11-30", headers={"Accept-Language": "de"})
    rows = {row["key"]: row for row in response.json()["rows"]}
    assert (rows["close"]["label"], rows["revenue"]["marks"][1]["label"]) == ("Clôture ajustée", "T4 2025")
    assert response.headers["content-language"] == "fr"


def test_the_summary_follows_the_language(client, market):
    response = client.get("/assets/ZZA/summary?from=2025-11-01&to=2025-11-30", headers={"Accept-Language": "en"})
    assert [m["label"] for m in response.json()["macro"]] == [
        "Fed funds rate", "10-year yield", "Inflation over a year", "Unemployment"]


def test_every_row_has_an_english_text(client, facts):
    english = client.get("/assets/ZZA/matrix?periods=2", headers={"Accept-Language": "en"}).json()["rows"]
    french = client.get("/assets/ZZA/matrix?periods=2").json()["rows"]
    assert all(e["label"] != f["label"] or e["key"] == "free_cash_flow" for e, f in zip(english, french))
    assert all(e["description"] != f["description"] for e, f in zip(english, french))


def test_a_wrong_method_still_says_which_ones_are_allowed(client):
    response = client.put("/assets")
    assert (response.status_code, response.json()["code"]) == (405, "invalid_request")
    assert "GET" in response.headers["allow"]


def test_the_summary_gives_the_fundamentals_and_the_filings_of_the_range(client, facts):
    body = client.get("/assets/ZZA/summary?from=2025-11-01&to=2025-11-30", headers={"Accept-Language": "en"}).json()
    assert [(row["key"], row["after"]) for row in body["fundamentals"]][:1] == [("revenue_ttm", 400.0)]
    assert body["filings"][0]["label"] == "Q4 2025" and body["filings"][0]["published_at"] == "2025-11-05"
    assert body["filings"][0]["metrics"][0] == {
        "key": "revenue", "label": "Revenue", "description": body["filings"][0]["metrics"][0]["description"],
        "unit": "usd_total", "value": 130.0, "change": None}


def test_the_matrix_known_at_a_past_date_shows_nothing_published_after_it(client, facts):
    # Sessions on 2025-10-31 and 2025-11-28; the yearly filing that gives the fourth quarter lands on 2025-11-05.
    before = client.get("/assets/ZZA/matrix?periods=3&as_of=2025-11-04").json()
    rows = {row["key"]: row for row in before["rows"]}
    assert before["periods"][-1]["start"] == "2025-10-01"
    assert rows["revenue"]["marks"][-1]["label"] == "T3 2025"
    assert rows["fed_funds"]["values"][-1] == 4.09
    october = client.get("/assets/ZZA/matrix?periods=3&as_of=2025-10-31").json()
    assert {row["key"]: row for row in october["rows"]}["fed_funds"]["values"][-1] is None
    after = client.get("/assets/ZZA/matrix?periods=3&as_of=2025-11-28").json()
    rows = {row["key"]: row for row in after["rows"]}
    assert after["periods"][-1]["start"] == "2025-11-01"
    assert rows["revenue"]["marks"][-1] == {"label": "T4 2025", "published_at": "2025-11-05", "is_new": True}


def test_a_future_date_is_today_and_the_summary_follows_the_date(client, facts):
    future = client.get("/assets/ZZA/matrix?periods=2&as_of=2999-01-01").json()
    assert future == client.get("/assets/ZZA/matrix?periods=2").json()
    summary = client.get("/assets/ZZA/summary?from=2025-10-01&to=2025-11-30&as_of=2025-11-04").json()
    assert summary["filings"] == [] and summary["fundamentals"][0]["after"] is None


def test_a_session_after_the_date_is_not_known_yet(client, market):
    # ZZA closes at 1100 on 2025-11-14, splits 10 for 1 on 2025-11-17 and closes at 120 on 2025-11-28.
    body = client.get("/assets/ZZA/matrix?periods=2&as_of=2025-11-14").json()
    rows = {row["key"]: row for row in body["rows"]}
    assert (rows["close"]["values"][-1], round(rows["return"]["values"][-1], 2)) == (1100.0, 10.0)
    summary = client.get("/assets/ZZA/summary?from=2025-11-01&to=2025-11-30&as_of=2025-11-14").json()
    assert round(summary["return"], 2) == 10.0


def test_an_end_later_than_the_date_stops_at_the_date(client, market):
    body = client.get("/assets/ZZA/matrix?periods=2&as_of=2025-10-30&until=2025-11-30").json()
    assert body["periods"][-1]["start"] == "2025-10-01"
