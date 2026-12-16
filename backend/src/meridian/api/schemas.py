from datetime import date

from pydantic import BaseModel, Field


class ErrorOut(BaseModel):
    detail: str


class AssetRef(BaseModel):
    ticker: str
    name: str
    currency: str | None


class AssetOut(AssetRef):
    type: str
    first_session: date
    last_session: date


class PeriodOut(BaseModel):
    start: date
    end: date
    partial: bool


class RowOut(BaseModel):
    key: str
    label: str
    unit: str
    values: list[float | None]


class MatrixOut(BaseModel):
    asset: AssetRef
    granularity: str
    periods: list[PeriodOut]
    rows: list[RowOut]
    warnings: list[str]


class MacroOut(BaseModel):
    key: str
    label: str
    unit: str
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
