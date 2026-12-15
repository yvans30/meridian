from collections.abc import Iterable
from typing import Protocol

from meridian.domain.models import AssetInfo, CorporateAction, FetchRequest, NormalizedRecord, PriceRecord


class UnsupportedAsset(Exception):
    pass


class ObservationProvider(Protocol):
    name: str
    publishes_exact_dates: bool

    def fetch(self, request: FetchRequest) -> Iterable[NormalizedRecord]: ...


class PriceProvider(Protocol):
    name: str

    def fetch_prices(self, request: FetchRequest) -> Iterable[PriceRecord]: ...


class CorporateActionProvider(Protocol):
    name: str

    def fetch_actions(self, ticker: str) -> Iterable[CorporateAction]: ...


class AssetDirectory(Protocol):
    name: str

    def lookup(self, ticker: str) -> AssetInfo | None: ...
