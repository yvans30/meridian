from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from meridian.domain.notices import Notice

PublishedAtSource = Literal["source", "collected"]
AsOfMode = Literal["strict", "soft"]
ActionType = Literal["split"]
AssetType = Literal["STOCK", "ETF"]
Outcome = Literal["inserted", "updated", "unchanged"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Asset(Frozen):
    id: int
    ticker: str
    asset_type: str
    listed_on: date | None = None


class Metric(Frozen):
    id: int
    code: str


class Source(Frozen):
    id: int
    provider: str


class Observation(Frozen):
    id: int
    asset_id: int
    metric_id: int
    source_id: int
    period_start: date | None
    period_end: date


class Vintage(Frozen):
    id: int
    observation_id: int
    value: Decimal
    published_at: AwareDatetime
    published_at_source: PublishedAtSource
    revision_number: int


class NormalizedRecord(Frozen):
    asset_ticker: str
    metric_code: str
    period_start: date | None
    period_end: date
    value: Decimal = Field(allow_inf_nan=False)
    published_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def period_must_be_ordered(self):
        if self.period_start is not None and self.period_start > self.period_end:
            raise ValueError("period_start must not be after period_end")
        return self


class FetchRequest(Frozen):
    ticker: str
    start: date | None = None
    end: date | None = None


class PriceRecord(Frozen):
    trade_date: date
    close: Decimal = Field(gt=0, allow_inf_nan=False)
    volume: Decimal | None = Field(default=None, ge=0, allow_inf_nan=False)


class CorporateAction(Frozen):
    ex_date: date
    action_type: ActionType
    ratio: Decimal = Field(gt=0, allow_inf_nan=False)


class AssetInfo(Frozen):
    ticker: str
    name: str
    asset_type: AssetType
    country: str
    currency: str
    listed_on: date | None = None


class AsOfQuery(Frozen):
    ticker: str
    metric_code: str
    as_of: AwareDatetime
    mode: AsOfMode = "strict"


class AsOfValue(Frozen):
    period_start: date | None
    period_end: date
    value: Decimal
    published_at: AwareDatetime
    revision_number: int
    date_approximate: bool


class IngestionResult(Frozen):
    run_id: int
    inserted: int
    skipped: int


class SyncResult(Frozen):
    ticker: str
    run_id: int
    prices_inserted: int
    prices_updated: int
    actions_inserted: int
    actions_updated: int
    actions_deleted: int
    prices_deleted: int = 0
    warnings: tuple[str, ...] = ()


class SyncFailure(Frozen):
    ticker: str
    error: str


class MatrixPeriod(Frozen):
    start: date
    end: date
    partial: bool


class CellMark(Frozen):
    label: str | None
    published_at: date
    is_new: bool


class MatrixRow(Frozen):
    key: str
    label: str
    description: str
    unit: str
    values: tuple[Decimal | None, ...]
    marks: tuple[CellMark | None, ...] = ()


class Matrix(Frozen):
    ticker: str
    granularity: str
    periods: tuple[MatrixPeriod, ...]
    rows: tuple[MatrixRow, ...]
    warnings: tuple[Notice, ...] = ()


class Change(Frozen):
    key: str
    label: str
    description: str
    unit: str
    before: Decimal | None
    after: Decimal | None


class FilingMetric(Frozen):
    key: str
    label: str
    description: str
    unit: str
    value: Decimal | None
    change: Decimal | None


class Filing(Frozen):
    label: str | None
    published_at: date
    metrics: tuple[FilingMetric, ...]


class Summary(Frozen):
    ticker: str
    start: date
    end: date
    partial: bool
    price_return: Decimal | None
    benchmark_return: Decimal | None
    spread: Decimal | None
    macro: tuple[Change, ...]
    fundamentals: tuple[Change, ...] = ()
    filings: tuple[Filing, ...] = ()
    warnings: tuple[Notice, ...] = ()
