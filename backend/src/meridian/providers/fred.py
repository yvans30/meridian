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
        FredSeries("UNRATE", "US_UNEMPLOYMENT", "UNEMPLOYMENT", "monthly", "flow"),
        FredSeries("GDPC1", "US_GDP", "GDP", "quarterly", "flow"),
    )
}


def _end_of_period(frequency: Frequency, start: date) -> date:
    months = {"monthly": 1, "quarterly": 3}[frequency]
    last_month = start.month + months - 1
    return date(start.year, last_month, calendar.monthrange(start.year, last_month)[1])


class FredProvider:
    name = "fred"
    publishes_exact_dates = True

    def __init__(
        self, api_key: str, client: httpx.Client | None = None, base_url: str = "https://api.stlouisfed.org/fred",
        page_size: int = 100000,
    ):
        self._api_key, self._base_url, self._page_size = api_key, base_url, page_size
        self._client = client or httpx.Client(timeout=30)

    def fetch(self, request: FetchRequest) -> Iterator[NormalizedRecord]:
        series = SERIES.get(request.ticker)
        if series is None:
            raise ValueError(f"no FRED series configured for {request.ticker!r}")
        offset = 0
        while True:
            payload = self._get(series, request, offset)
            observations = payload["observations"]
            for observation in observations:
                record = self._record(series, observation)
                if record is not None:
                    yield record
            offset += len(observations)
            if not observations or offset >= payload["count"]:
                return

    def _get(self, series: FredSeries, request: FetchRequest, offset: int) -> dict:
        params = {"series_id": series.fred_id, "api_key": self._api_key, "file_type": "json",
                  "realtime_start": EARLIEST_REALTIME, "realtime_end": LATEST_REALTIME,
                  "limit": self._page_size, "offset": offset}
        if request.start:
            params["observation_start"] = request.start.isoformat()
        if request.end:
            params["observation_end"] = request.end.isoformat()
        try:
            response = self._client.get(f"{self._base_url}/series/observations", params=params)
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
