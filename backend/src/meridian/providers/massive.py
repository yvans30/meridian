import json
import time
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from urllib.parse import quote

import httpx

from meridian.domain.models import AssetInfo, CorporateAction, FetchRequest, PriceRecord
from meridian.providers.base import UnsupportedAsset

ASSET_TYPES = {"CS": "STOCK", "ETF": "ETF"}
RATE_LIMIT_RETRIES = 3
RATE_LIMIT_WAIT_SECONDS = 20
MAX_PAGES = 100


class MassiveError(Exception):
    pass


def _origin(url: httpx.URL) -> tuple[str, str, int | None]:
    return url.scheme, url.host, url.port


class MassiveProvider:
    name = "massive"

    def __init__(
        self, api_key: str, client: httpx.Client | None = None, base_url: str = "https://api.massive.com",
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._api_key, self._base_url, self._sleep = api_key, base_url, sleep
        self._client = client or httpx.Client(timeout=30)

    def lookup(self, ticker: str) -> AssetInfo | None:
        label = f"asset lookup for {ticker}"
        url = f"{self._base_url}/v3/reference/tickers/{quote(ticker, safe='')}"
        payload = self._get(url, None, label, missing_is_none=True)
        if payload is None:
            return None
        details = payload.get("results")
        if not details:
            raise MassiveError(f"Massive {label} returned no result")
        asset_type = ASSET_TYPES.get(details.get("type"))
        if asset_type is None or details.get("locale") != "us" or details.get("currency_name") != "usd":
            raise UnsupportedAsset(f"{ticker} is not a US stock or ETF quoted in USD")
        try:
            listed_on = date.fromisoformat(details["list_date"]) if details.get("list_date") else None
        except (ValueError, TypeError):
            raise MassiveError(f"Massive {label} returned an invalid list_date") from None
        return AssetInfo(
            ticker=details["ticker"], name=details["name"], asset_type=asset_type, country="USA", currency="USD",
            listed_on=listed_on)

    def fetch_prices(self, request: FetchRequest) -> Iterator[PriceRecord]:
        if request.start is None or request.end is None:
            raise ValueError("Massive prices need both a start and an end date")
        url = (f"{self._base_url}/v2/aggs/ticker/{quote(request.ticker, safe='')}/range/1/day/"
               f"{request.start.isoformat()}/{request.end.isoformat()}")
        for bar in self._results(url, {"adjusted": "false", "limit": 50000}, f"prices for {request.ticker}"):
            # Massive stamps some bars at 02:00 UTC, still the previous day in New York.
            trade_date = datetime.fromtimestamp(int(bar["t"]) / 1000, UTC).date()
            yield PriceRecord(trade_date=trade_date, close=bar["c"], volume=bar.get("v"))

    def fetch_actions(self, ticker: str) -> Iterator[CorporateAction]:
        url, params = f"{self._base_url}/v3/reference/splits", {"ticker": ticker, "limit": 1000}
        ex_dates = set()
        for split in self._results(url, params, f"splits for {ticker}"):
            if split.get("ticker", ticker) != ticker:
                raise MassiveError(f"Massive splits for {ticker} contain a split of {split['ticker']}")
            ex_date = date.fromisoformat(split["execution_date"])
            if ex_date in ex_dates:
                raise MassiveError(f"Massive splits for {ticker} contain two splits dated {ex_date}")
            ex_dates.add(ex_date)
            ratio = Decimal(split["split_to"]) / Decimal(split["split_from"])
            yield CorporateAction(ex_date=ex_date, action_type="split", ratio=ratio)

    def _results(self, url: str, params: dict | None, label: str) -> Iterator[dict]:
        for page in range(MAX_PAGES):
            payload = self._get(url, params, label)
            if page and "results" not in payload:
                raise MassiveError(f"Massive {label} returned a next page without results")
            yield from payload.get("results", [])
            url, params = payload.get("next_url"), None
            if not url:
                return
            self._check_origin(url, label)
        raise MassiveError(f"Massive {label} returned more than {MAX_PAGES} pages")

    def _check_origin(self, url: str, label: str) -> None:
        try:
            same = _origin(httpx.URL(url)) == _origin(httpx.URL(self._base_url))
        except httpx.InvalidURL:
            same = False
        if not same:
            raise MassiveError(f"Massive {label} returned a next page on an unexpected host")

    def _get(self, url: str, params: dict | None, label: str, missing_is_none: bool = False) -> dict | None:
        headers = {"Authorization": f"Bearer {self._api_key}"}
        for attempt in range(RATE_LIMIT_RETRIES + 1):
            try:
                response = self._client.get(url, params=params, headers=headers, follow_redirects=False)
            except httpx.RequestError as error:
                raise MassiveError(f"Massive {label} request failed: {type(error).__name__}") from None
            if response.status_code != 429 or attempt == RATE_LIMIT_RETRIES:
                break
            self._sleep(RATE_LIMIT_WAIT_SECONDS)
        if response.status_code == 404 and missing_is_none:
            return None
        if not response.is_success:
            raise MassiveError(f"Massive {label} request failed with status {response.status_code}")
        try:
            payload = json.loads(response.content, parse_float=Decimal)
        except ValueError:
            raise MassiveError(f"Massive {label} returned invalid JSON") from None
        if not isinstance(payload, dict) or payload.get("status") not in ("OK", "DELAYED"):
            raise MassiveError(f"Massive {label} returned an unexpected response")
        return payload
