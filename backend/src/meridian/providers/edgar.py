from collections.abc import Iterator
from datetime import UTC, date, datetime, time
from decimal import Decimal

import httpx

from meridian.domain.models import FetchRequest, Frozen, NormalizedRecord

CONCEPTS = {
    "REVENUE": ("RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "Revenues", "SalesRevenueNet"),
    "NET_INCOME": ("NetIncomeLoss", "ProfitLoss"),
    "EPS_DILUTED": ("EarningsPerShareDiluted",),
    "OPERATING_INCOME": ("OperatingIncomeLoss",),
    "OPERATING_CASH": ("NetCashProvidedByUsedInOperatingActivities",),
    "CAPEX": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
}
UNITS = {"EPS_DILUTED": "USD/shares"}
FORMS = ("10-K", "10-Q")
DURATIONS = ((80, 100), (150, 200), (250, 290), (350, 380))


class Normalized(Frozen):
    records: tuple[NormalizedRecord, ...]
    missing: tuple[str, ...]


def _lasting(fact: dict) -> bool:
    days = (date.fromisoformat(fact["end"]) - date.fromisoformat(fact["start"])).days
    return any(low <= days <= high for low, high in DURATIONS)


def normalize(ticker: str, companyfacts: dict) -> Normalized:
    available = companyfacts.get("facts", {}).get("us-gaap", {})
    records, missing = [], []
    for metric, concepts in CONCEPTS.items():
        candidates = [
            (fact["filed"], rank, fact) for rank, concept in enumerate(concepts)
            for fact in available.get(concept, {}).get("units", {}).get(UNITS.get(metric, "USD"), [])
            if "start" in fact and fact["form"] in FORMS and _lasting(fact)
        ]
        if not candidates:
            missing.append(metric)
            continue
        first = {}
        for filed, rank, fact in sorted(candidates, key=lambda c: c[:2]):
            first.setdefault((fact["start"], fact["end"]), fact)
        for (start, end), fact in sorted(first.items()):
            published = datetime.combine(date.fromisoformat(fact["filed"]), time.min, tzinfo=UTC)
            records.append(NormalizedRecord(
                asset_ticker=ticker, metric_code=metric, period_start=date.fromisoformat(start),
                period_end=date.fromisoformat(end), value=Decimal(str(fact["val"])), published_at=published))
    return Normalized(records=tuple(records), missing=tuple(missing))


class EdgarError(Exception):
    pass


class EdgarClient:
    def __init__(self, user_agent: str, client: httpx.Client | None = None, base_url: str = "https://data.sec.gov"):
        self._user_agent, self._base_url = user_agent, base_url
        self._client = client or httpx.Client(timeout=60)

    def company_facts(self, cik: int) -> dict:
        return self._get(f"{self._base_url}/api/xbrl/companyfacts/CIK{cik:010d}.json")

    def submissions(self, cik: int) -> dict:
        return self._get(f"{self._base_url}/submissions/CIK{cik:010d}.json")

    def ticker_index(self) -> dict[str, int]:
        payload = self._get("https://www.sec.gov/files/company_tickers.json")
        return {entry["ticker"]: entry["cik_str"] for entry in payload.values()}

    def _get(self, url: str) -> dict:
        try:
            response = self._client.get(url, headers={"User-Agent": self._user_agent})
        except httpx.RequestError as error:
            raise EdgarError(f"EDGAR request failed: {type(error).__name__}") from None
        if response.is_error:
            raise EdgarError(f"EDGAR request failed with status {response.status_code}")
        return response.json()


class EdgarProvider:
    name = "sec_edgar"
    publishes_exact_dates = True

    def __init__(self, client: EdgarClient, cik: int):
        self._client, self._cik = client, cik
        self.missing: tuple[str, ...] = ()

    def fetch(self, request: FetchRequest) -> Iterator[NormalizedRecord]:
        result = normalize(request.ticker, self._client.company_facts(self._cik))
        self.missing = result.missing
        yield from result.records
