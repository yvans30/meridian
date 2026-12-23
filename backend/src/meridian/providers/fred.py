import calendar
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Literal

import httpx

from meridian.domain.models import FetchRequest, NormalizedRecord

Frequency = Literal["daily", "monthly", "quarterly"]
Nature = Literal["stock", "flow"]
EARLIEST_REALTIME = "1776-07-04"
LATEST_REALTIME = "9999-12-31"


class FredError(Exception):
    pass


@dataclass(frozen=True)
class FredSeries:
    fred_id: str
    ticker: str
    metric_code: str
    frequency: Frequency
    nature: Nature


SERIES = {
    series.ticker: series
    for series in (
        FredSeries("FEDFUNDS", "US_FED_FUNDS", "FED_FUNDS", "monthly", "flow"),
        FredSeries("DGS10", "US10Y", "US10Y", "daily", "stock"),
        FredSeries("CPIAUCSL", "US_CPI", "CPI", "monthly", "flow"),
        FredSeries("CPIAUCNS", "US_CPI_NSA", "CPI", "monthly", "flow"),
        FredSeries("UNRATE", "US_UNEMPLOYMENT", "UNEMPLOYMENT", "monthly", "flow"),
        FredSeries("GDPC1", "US_GDP", "GDP", "quarterly", "flow"),
    )
}


def _end_of_period(frequency: Frequency, start: date) -> date:
    if frequency == "daily":
        return start
    months = {"monthly": 1, "quarterly": 3}[frequency]
    last_month = start.month + months - 1
    return date(start.year, last_month, calendar.monthrange(start.year, last_month)[1])


class FredProvider:
    name = "fred"
    publishes_exact_dates = True

    def __init__(
        self, api_key: str, client: httpx.Client | None = None, base_url: str = "https://api.stlouisfed.org/fred",
        page_size: int = 100000, max_vintage_dates: int = 2000,
    ):
        self._api_key, self._base_url, self._page_size = api_key, base_url, page_size
        self._max_vintage_dates = max_vintage_dates
        self._client = client or httpx.Client(timeout=30)

    def fetch(self, request: FetchRequest) -> Iterator[NormalizedRecord]:
        series = SERIES.get(request.ticker)
        if series is None:
            raise ValueError(f"no FRED series configured for {request.ticker!r}")
        for start, end in self._realtime_windows(series):
            for observation in self._observations(series, request, start, end):
                # FRED moves older publications up to the window start; the previous window already has them.
                if start != EARLIEST_REALTIME and observation["realtime_start"] == start:
                    continue
                record = self._record(series, observation)
                if record is not None:
                    yield record

    def _realtime_windows(self, series: FredSeries) -> list[tuple[str, str]]:
        if series.frequency != "daily":
            return [(EARLIEST_REALTIME, LATEST_REALTIME)]
        days = list(self._pages("series/vintagedates", series, "vintage_dates", {}, limit=10000))
        # Neighbouring windows share one date so that a revision made on it is read once.
        cuts = days[self._max_vintage_dates - 1:-1:self._max_vintage_dates - 1]
        return list(zip([EARLIEST_REALTIME, *cuts], [*cuts, LATEST_REALTIME]))

    def _observations(self, series: FredSeries, request: FetchRequest, start: str, end: str) -> Iterator[dict]:
        params = {"realtime_start": start, "realtime_end": end}
        if request.start:
            params["observation_start"] = request.start.isoformat()
        if request.end:
            params["observation_end"] = request.end.isoformat()
        return self._pages("series/observations", series, "observations", params, limit=self._page_size)

    def _pages(self, path: str, series: FredSeries, key: str, params: dict, limit: int) -> Iterator:
        offset = 0
        while True:
            payload = self._get(path, series, params | {"limit": limit, "offset": offset})
            yield from payload[key]
            offset += len(payload[key])
            if not payload[key] or offset >= payload["count"]:
                return

    def _get(self, path: str, series: FredSeries, params: dict) -> dict:
        query = {"series_id": series.fred_id, "api_key": self._api_key, "file_type": "json"} | params
        try:
            response = self._client.get(f"{self._base_url}/{path}", params=query)
        except httpx.RequestError as error:
            raise FredError(f"FRED request failed for series {series.fred_id}: {type(error).__name__}") from None
        if response.is_error:
            raise FredError(f"FRED request failed with status {response.status_code} for series {series.fred_id}")
        return response.json()

    def _record(self, series: FredSeries, observation: dict) -> NormalizedRecord | None:
        if observation["value"] == ".":
            return None
        day = date.fromisoformat(observation["date"])
        stock = series.nature == "stock"
        published = date.fromisoformat(observation["realtime_start"])
        return NormalizedRecord(
            asset_ticker=series.ticker, metric_code=series.metric_code,
            period_start=None if stock else day, period_end=day if stock else _end_of_period(series.frequency, day),
            value=Decimal(observation["value"]), published_at=datetime.combine(published, time.min, tzinfo=UTC),
        )
