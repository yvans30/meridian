from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


Unit = Literal["usd", "usd_total", "percent", "points", "shares"]
Granularity = Literal["day", "week", "month", "quarter", "year"]
UNIT_HELP = "percent and points are in percentage points: 20.0 means 20 %"


class ErrorOut(BaseModel):
    detail: str


class AssetRef(BaseModel):
    ticker: str
    name: str
    currency: str | None


class AssetOut(AssetRef):
    type: Literal["STOCK", "ETF"]
    first_session: date
    last_session: date


class PeriodOut(BaseModel):
    start: date
    end: date
    partial: bool


class CellMarkOut(BaseModel):
    label: str | None
    published_at: date
    is_new: bool


class RowOut(BaseModel):
    key: str
    label: str
    description: str
    unit: Unit = Field(description=UNIT_HELP)
    values: list[float | None]
    marks: list[CellMarkOut | None] = []


class MatrixOut(BaseModel):
    asset: AssetRef
    granularity: Granularity
    periods: list[PeriodOut]
    rows: list[RowOut]
    warnings: list[str]


class MacroOut(BaseModel):
    key: str
    label: str
    description: str
    unit: Unit = Field(description=UNIT_HELP)
    before: float | None
    after: float | None


class SummaryOut(BaseModel):
    asset: AssetRef
    start: date = Field(serialization_alias="from")
    end: date = Field(serialization_alias="to")
    partial: bool
    price_return: float | None = Field(serialization_alias="return")
    benchmark_return: float | None
    spread: float | None
    macro: list[MacroOut]
    warnings: list[str]
