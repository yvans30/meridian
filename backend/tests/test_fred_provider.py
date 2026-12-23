import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from meridian.domain.models import FetchRequest
from meridian.providers.fred import FredError, FredProvider, _end_of_period

UTC = timezone.utc
FIXTURE = Path(__file__).parent / "fixtures" / "fred_gdpc1_synthetic.json"
OBSERVATIONS = json.loads(FIXTURE.read_text())["observations"]


def provider_for(observations, seen=None, page_size=100000):
    def handler(request):
        if seen is not None:
            seen.append(request)
        offset = int(request.url.params["offset"])
        limit = int(request.url.params["limit"])
        page = observations[offset:offset + limit]
        return httpx.Response(200, json={"count": len(observations), "observations": page})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return FredProvider(api_key="secret", client=client, page_size=page_size)


def obs(day, value, realtime_start="2024-05-01"):
    return {"realtime_start": realtime_start, "realtime_end": "9999-12-31", "date": day, "value": value}


def test_gdp_vintages_become_quarterly_records_published_at_their_realtime_start():
    records = list(provider_for(OBSERVATIONS).fetch(FetchRequest(ticker="US_GDP")))
    first = records[0]
    assert (first.asset_ticker, first.metric_code) == ("US_GDP", "GDP")
    assert (first.period_start, first.period_end) == (date(2024, 1, 1), date(2024, 3, 31))
    assert first.published_at == datetime(2024, 4, 25, tzinfo=UTC)
    assert [r.value for r in records[:3]] == [Decimal("22000.123456789"), Decimal("22100.5"), Decimal("22150.25")]


def test_missing_values_are_skipped():
    records = list(provider_for(OBSERVATIONS).fetch(FetchRequest(ticker="US_GDP")))
    assert len(records) == 4
    assert all(r.value > 0 for r in records)


def test_a_stock_series_has_no_period_start():
    records = list(alfred_provider([obs("2024-03-15", "4.25")], ["2024-05-01"], []).fetch(FetchRequest(ticker="US10Y")))
    assert (records[0].period_start, records[0].period_end) == (None, date(2024, 3, 15))


def test_monthly_period_ends_on_the_last_day_of_the_month():
    records = list(provider_for([obs("2024-02-01", "310.5")]).fetch(FetchRequest(ticker="US_CPI")))
    assert (records[0].period_start, records[0].period_end) == (date(2024, 2, 1), date(2024, 2, 29))


def test_request_carries_the_key_the_full_vintage_range_and_the_dates():
    seen = []
    list(provider_for(OBSERVATIONS, seen).fetch(FetchRequest(ticker="US_GDP", start=date(2020, 1, 1))))
    params = seen[0].url.params
    assert params["series_id"] == "GDPC1" and params["api_key"] == "secret" and params["file_type"] == "json"
    assert (params["realtime_start"], params["realtime_end"]) == ("1776-07-04", "9999-12-31")
    assert params["observation_start"] == "2020-01-01" and "observation_end" not in params


def test_every_page_is_fetched():
    seen = []
    records = list(provider_for(OBSERVATIONS, seen, page_size=2).fetch(FetchRequest(ticker="US_GDP")))
    assert len(seen) == 3 and len(records) == 4


def test_unknown_ticker_is_rejected():
    with pytest.raises(ValueError):
        list(provider_for([]).fetch(FetchRequest(ticker="NOPE")))


def test_http_errors_are_raised():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(500)))
    with pytest.raises(FredError) as exc_info:
        list(FredProvider(api_key="secret", client=client).fetch(FetchRequest(ticker="US_GDP")))
    assert "secret" not in str(exc_info.value) and "500" in str(exc_info.value)


def test_network_errors_do_not_leak_the_key():
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(FredError) as exc_info:
        list(FredProvider(api_key="secret", client=client).fetch(FetchRequest(ticker="US_GDP")))
    assert "secret" not in str(exc_info.value) and "ConnectError" in str(exc_info.value)


def alfred_provider(rows, vintage_dates, seen):
    def handler(request):
        params = request.url.params
        if request.url.path.endswith("/vintagedates"):
            return httpx.Response(200, json={"count": len(vintage_dates), "vintage_dates": vintage_dates})
        start, end = params["realtime_start"], params["realtime_end"]
        if sum(start <= day <= end for day in vintage_dates) > 3:
            return httpx.Response(400)
        seen.append((start, end))
        clipped = [row | {"realtime_start": max(row["realtime_start"], start)}
                   for row in rows if row["realtime_start"] <= end and row["realtime_end"] >= start]
        return httpx.Response(200, json={"count": len(clipped), "observations": clipped})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return FredProvider(api_key="secret", client=client, max_vintage_dates=3)


def test_a_daily_series_is_read_in_windows_without_inventing_publications():
    days = [f"2024-01-0{n}" for n in range(1, 8)]
    revised_on_a_boundary = [
        obs("2024-01-01", "4.00", days[0]) | {"realtime_end": days[1]}, obs("2024-01-01", "4.05", days[2])]
    rows = revised_on_a_boundary + [obs(day, "4.10", day) for day in days[1:]]
    seen = []
    records = list(alfred_provider(rows, days, seen).fetch(FetchRequest(ticker="US10Y")))
    assert seen == [("1776-07-04", days[2]), (days[2], days[4]), (days[4], "9999-12-31")]
    published = [(r.period_end.day, r.value, r.published_at.day) for r in records]
    expected = [(1, Decimal("4.00"), 1), (1, Decimal("4.05"), 3)] + [(n, Decimal("4.10"), n) for n in range(2, 8)]
    assert sorted(published) == sorted(expected)


def test_the_unadjusted_price_index_is_a_monthly_series_of_its_own():
    record = next(iter(provider_for([obs("2025-11-01", "324.122")]).fetch(FetchRequest(ticker="US_CPI_NSA"))))
    assert (record.asset_ticker, record.metric_code, record.period_end) == ("US_CPI_NSA", "CPI", date(2025, 11, 30))


def test_a_daily_period_ends_on_its_own_day():
    assert _end_of_period("daily", date(2024, 2, 9)) == date(2024, 2, 9)
