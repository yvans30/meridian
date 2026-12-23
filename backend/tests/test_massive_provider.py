import json
from datetime import date
from decimal import Decimal

import httpx
import pytest

from meridian.domain.models import CorporateAction, FetchRequest, PriceRecord
from meridian.providers.base import UnsupportedAsset
from meridian.providers.massive import MassiveError, MassiveProvider

NOV_14 = 1763096400000
WINDOW = FetchRequest(ticker="NFLX", start=date(2025, 11, 13), end=date(2025, 11, 18))


def provider(*responses, seen=None, sleeps=None):
    queue = list(responses)

    def handler(request):
        if seen is not None:
            seen.append(request)
        status, body = queue.pop(0)
        return httpx.Response(status, content=body if isinstance(body, str) else json.dumps(body))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return MassiveProvider("secret", client, sleep=(sleeps if sleeps is not None else []).append)


def details(kind="CS", locale="us", currency="usd"):
    result = {"ticker": "NFLX", "name": "NetFlix Inc", "type": kind, "locale": locale, "currency_name": currency}
    return 200, {"status": "OK", "results": result}


def test_bars_are_raw_exact_and_dated_in_utc():
    seen = []
    body = '{"status": "DELAYED", "results": [{"c": 1112.17, "v": 4.760713e+06, "t": %d}, {"c": 1, "t": %d}]}'
    records = list(provider((200, body % (NOV_14, NOV_14 + 86_400_000)), seen=seen).fetch_prices(WINDOW))
    assert records[0] == PriceRecord(trade_date=date(2025, 11, 14), close=Decimal("1112.17"), volume=Decimal("4760713"))
    assert records[1].volume is None
    assert seen[0].url.path == "/v2/aggs/ticker/NFLX/range/1/day/2025-11-13/2025-11-18"
    assert seen[0].url.params["adjusted"] == "false" and seen[0].headers["Authorization"] == "Bearer secret"
    assert "secret" not in str(seen[0].url)


@pytest.mark.parametrize(("timestamp", "session"), [
    (1797213600000, date(2026, 12, 14)), (NOV_14, date(2025, 11, 14))])
def test_the_session_date_is_the_utc_date_for_both_timestamp_shapes(timestamp, session):
    body = {"status": "OK", "results": [{"c": 1, "t": timestamp}]}
    assert [r.trade_date for r in provider((200, body)).fetch_prices(WINDOW)] == [session]


def test_prices_require_a_start_and_an_end():
    seen = []
    with pytest.raises(ValueError):
        list(provider(seen=seen).fetch_prices(FetchRequest(ticker="NFLX", start=date(2025, 11, 13))))
    assert seen == []


def test_split_ratio_is_new_shares_per_old_one():
    seen = []
    body = {"status": "OK", "results": [{"execution_date": "2025-11-17", "split_from": 1, "split_to": 10}]}
    assert list(provider((200, body), seen=seen).fetch_actions("NFLX")) == [
        CorporateAction(ex_date=date(2025, 11, 17), action_type="split", ratio=Decimal("10"))]
    assert seen[0].url.path == "/v3/reference/splits" and seen[0].url.params["ticker"] == "NFLX"


def test_next_page_is_followed_and_another_host_is_refused():
    split = {"execution_date": "2004-02-12", "split_from": 1, "split_to": 2}
    first = {"status": "OK", "results": [split], "next_url": "https://api.massive.com/v3/reference/splits?cursor=a"}
    seen = []
    second = {"status": "OK", "results": [{**split, "execution_date": "2015-07-15"}]}
    pages = provider((200, first), (200, second), seen=seen)
    assert len(list(pages.fetch_actions("NFLX"))) == 2
    assert seen[1].url.params["cursor"] == "a" and seen[1].headers["Authorization"] == "Bearer secret"
    for elsewhere in ("https://evil.test/x", "http://api.massive.com/x", "https://api.massive.com:8443/x", "/x"):
        seen = []
        with pytest.raises(MassiveError):
            list(provider((200, {**first, "next_url": elsewhere}), seen=seen).fetch_actions("NFLX"))
        assert len(seen) == 1


def test_two_splits_on_the_same_date_are_refused_even_across_pages():
    split = {"execution_date": "2004-02-12", "split_from": 1, "split_to": 2}
    first = {"status": "OK", "results": [split], "next_url": "https://api.massive.com/v3/reference/splits?cursor=a"}
    second = {"status": "OK", "results": [{**split, "split_to": 3}]}
    with pytest.raises(MassiveError, match="2004-02-12"):
        list(provider((200, first), (200, second)).fetch_actions("NFLX"))


def test_a_split_of_another_ticker_is_refused():
    split = {"ticker": "NFLX", "execution_date": "2004-02-12", "split_from": 1, "split_to": 2}
    body = {"status": "OK", "results": [split, {**split, "ticker": "AAPL", "execution_date": "2020-08-31"}]}
    with pytest.raises(MassiveError, match="AAPL"):
        list(provider((200, body)).fetch_actions("NFLX"))


def test_a_self_looping_next_page_stops_after_100_pages():
    url = "https://api.massive.com/v3/reference/splits?cursor=a"
    page, seen = (200, {"status": "OK", "results": [], "next_url": url}), []
    with pytest.raises(MassiveError, match="100 pages"):
        list(provider(*[page] * 100, seen=seen).fetch_actions("NFLX"))
    assert len(seen) == 100


def test_rate_limit_is_retried_three_times_then_fails():
    sleeps = []
    ok = (200, {"status": "OK"})
    assert list(provider((429, {}), (429, {}), ok, sleeps=sleeps).fetch_prices(WINDOW)) == []
    assert sleeps == [20, 20]
    sleeps = []
    with pytest.raises(MassiveError) as error:
        list(provider(*[(429, {})] * 4, sleeps=sleeps).fetch_prices(WINDOW))
    assert "secret" not in str(error.value) and sleeps == [20, 20, 20]


@pytest.mark.parametrize("response", [
    (500, {}), (404, {}), (302, {}), (200, "<html>"), (200, []), (200, {"status": "ERROR"}), (200, {})])
def test_an_incomplete_read_raises(response):
    split = {"execution_date": "2004-02-12", "split_from": 1, "split_to": 2}
    first = {"status": "OK", "results": [split], "next_url": "https://api.massive.com/v3/reference/splits?cursor=a"}
    with pytest.raises(MassiveError) as error:
        list(provider((200, first), response).fetch_actions("NFLX"))
    assert "secret" not in str(error.value) and "https" not in str(error.value)


def test_network_errors_do_not_leak_the_key_or_the_url():
    def handler(request):
        raise httpx.ConnectError(f"cannot reach {request.url} with {request.headers['Authorization']}", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(MassiveError) as error:
        list(MassiveProvider("secret", client).fetch_actions("NFLX"))
    assert "secret" not in str(error.value) and "https" not in str(error.value) and "ConnectError" in str(error.value)
    assert error.value.__suppress_context__


def test_lookup_maps_types_and_refuses_the_rest():
    stock = provider(details()).lookup("NFLX")
    assert (stock.ticker, stock.name, stock.asset_type) == ("NFLX", "NetFlix Inc", "STOCK")
    assert (stock.country, stock.currency) == ("USA", "USD")
    assert provider(details(kind="ETF")).lookup("NFLX").asset_type == "ETF"
    assert provider((404, {"status": "NOT_FOUND"})).lookup("ZZZZ") is None
    for response in (details(kind="WARRANT"), details(locale="global"), details(currency="eur")):
        with pytest.raises(UnsupportedAsset):
            provider(response).lookup("NFLX")


def test_a_ticker_cannot_change_the_request_path():
    seen = []
    assert provider((404, {}), seen=seen).lookup("A/../B?x=1") is None
    assert seen[0].url.raw_path == b"/v3/reference/tickers/A%2F..%2FB%3Fx%3D1"


def test_a_next_page_without_results_raises_instead_of_truncating():
    split = {"execution_date": "2004-02-12", "split_from": 1, "split_to": 2}
    first = {"status": "OK", "results": [split], "next_url": "https://api.massive.com/v3/reference/splits?cursor=a"}
    with pytest.raises(MassiveError):
        list(provider((200, first), (200, {"status": "OK"})).fetch_actions("NFLX"))
    assert list(provider((200, {"status": "OK"})).fetch_actions("NFLX")) == []


def test_lookup_reads_the_listing_date():
    status, body = details()
    body["results"]["list_date"] = "2026-06-12"
    assert provider((status, body)).lookup("NFLX").listed_on == date(2026, 6, 12)
    assert provider(details()).lookup("NFLX").listed_on is None


def test_a_malformed_listing_date_is_a_massive_error():
    status, body = details()
    body["results"]["list_date"] = "soon"
    with pytest.raises(MassiveError, match="list_date"):
        provider((status, body)).lookup("NFLX")


def test_a_listing_date_that_is_not_text_is_a_massive_error():
    status, body = details()
    body["results"]["list_date"] = 20260612
    with pytest.raises(MassiveError, match="list_date"):
        provider((status, body)).lookup("NFLX")
