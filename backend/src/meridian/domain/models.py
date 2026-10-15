from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

PublishedAtSource = Literal["source", "collected"]
AsOfMode = Literal["strict", "soft"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Asset(Frozen):
    id: int
    ticker: str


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
