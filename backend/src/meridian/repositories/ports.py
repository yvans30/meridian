from contextlib import AbstractContextManager
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

from meridian.domain.models import (
    Asset, AssetInfo, AsOfQuery, AsOfValue, CorporateAction, Metric, Observation, Outcome, PriceRecord,
    PublishedAtSource, Source, Vintage,
)


class AssetRepository(Protocol):
    def get_by_ticker(self, ticker: str) -> Asset | None: ...

    def create(self, info: AssetInfo) -> Asset: ...

    def list_tracked(self) -> list[Asset]: ...

    def set_listed_on(self, asset_id: int, day: date) -> None: ...


class PriceRepository(Protocol):
    def upsert(self, asset_id: int, source_id: int, record: PriceRecord) -> Outcome: ...

    def delete_before(self, asset_id: int, day: date) -> int: ...


class CorporateActionRepository(Protocol):
    def upsert(self, asset_id: int, source_id: int, action: CorporateAction) -> Outcome: ...

    def delete_missing(self, asset_id: int, source_id: int, keep: list[date]) -> int: ...

    def count(self, asset_id: int, source_id: int) -> int: ...

    def delete_before(self, asset_id: int, day: date) -> int: ...


class MetricRepository(Protocol):
    def get_by_code(self, code: str) -> Metric | None: ...


class SourceRepository(Protocol):
    def get_by_provider(self, provider: str) -> Source | None: ...


class ObservationRepository(Protocol):
    def transaction(self) -> AbstractContextManager[object]: ...

    def get_or_create(
        self, asset_id: int, metric_id: int, source_id: int, period_start: date | None, period_end: date
    ) -> Observation: ...

    def latest_vintage(self, observation_id: int) -> Vintage | None: ...

    def vintage_exists(self, observation_id: int, published_at: datetime) -> bool: ...

    def add_vintage(
        self, observation_id: int, value: Decimal, published_at: datetime, published_at_source: PublishedAtSource
    ) -> Vintage: ...

    def as_of(self, query: AsOfQuery) -> list[AsOfValue]: ...


class IngestionRunRepository(Protocol):
    def start(self, source_id: int, scope: str) -> int: ...

    def finish(self, run_id: int, status: str, error: str | None = None) -> None: ...
