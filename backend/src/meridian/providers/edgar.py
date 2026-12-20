from datetime import UTC, date, datetime, time
from decimal import Decimal

from meridian.domain.models import Frozen, NormalizedRecord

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
