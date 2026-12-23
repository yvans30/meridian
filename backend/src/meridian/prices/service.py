from collections import Counter
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import date, datetime, timedelta
from typing import get_args
from zoneinfo import ZoneInfo

from meridian.domain.models import (
    Asset, AssetInfo, AssetType, CorporateAction, FetchRequest, PriceRecord, Source, SyncFailure, SyncResult,
)
from meridian.providers.base import AssetDirectory, CorporateActionProvider, PriceProvider, UnsupportedAsset
from meridian.repositories.ports import (
    AssetRepository, CorporateActionRepository, IngestionRunRepository, PriceRepository, SourceRepository,
)

NEW_YORK = ZoneInfo("America/New_York")
HISTORY = timedelta(days=731)


class UnknownTicker(Exception):
    pass


class InvalidProviderData(Exception):
    pass


def _check_session_date(day: date, start: date) -> None:
    if day.weekday() >= 5:
        raise InvalidProviderData(f"bar dated {day} falls on a weekend")
    if day < start:
        raise InvalidProviderData(f"bar dated {day} is before the requested start {start}")


class PriceService:
    def __init__(
        self, assets: AssetRepository, sources: SourceRepository, prices: PriceRepository,
        actions: CorporateActionRepository, runs: IngestionRunRepository, directory: AssetDirectory,
        price_provider: PriceProvider, action_provider: CorporateActionProvider,
        transaction: Callable[[], AbstractContextManager], clock: Callable[[], datetime],
    ):
        self._assets, self._sources, self._prices, self._actions, self._runs = assets, sources, prices, actions, runs
        self._directory, self._price_provider, self._action_provider = directory, price_provider, action_provider
        self._transaction, self._clock = transaction, clock

    def add(self, ticker: str) -> SyncResult:
        ticker = ticker.upper()
        asset = self._assets.get_by_ticker(ticker)
        if asset is not None:
            return self._sync(self._supported(asset))
        info = self._directory.lookup(ticker)
        if info is None:
            raise UnknownTicker(ticker)
        return self._sync(info.model_copy(update={"ticker": ticker}))

    def refresh(self, ticker: str | None = None) -> list[SyncResult | SyncFailure]:
        if ticker is None:
            return [self._try_sync(asset) for asset in self._assets.list_tracked()]
        asset = self._assets.get_by_ticker(ticker.upper())
        if asset is None:
            raise UnknownTicker(ticker.upper())
        return [self._sync(self._supported(asset))]

    def _supported(self, asset: Asset) -> Asset:
        if asset.asset_type not in get_args(AssetType):
            raise UnsupportedAsset(f"{asset.ticker} is not a stock or ETF")
        return asset

    def _try_sync(self, asset: Asset) -> SyncResult | SyncFailure:
        try:
            return self._sync(asset)
        except Exception as error:
            return SyncFailure(ticker=asset.ticker, error=str(error))

    def _sync(self, asset: Asset | AssetInfo) -> SyncResult:
        price_source = self._source(self._price_provider.name)
        action_source = self._source(self._action_provider.name)
        run_id = self._runs.start(price_source.id, f"{asset.ticker} prices+splits")
        try:
            listed_on, warnings = self._listing_date(asset), []
            if listed_on and listed_on > self._clock().astimezone(NEW_YORK).date():
                # A wrong date would delete the whole history: better none than that one.
                warnings.append(f"listing date {listed_on} is in the future, ignored")
                listed_on = None
                if isinstance(asset, AssetInfo):
                    asset = asset.model_copy(update={"listed_on": None})
            bars, splits, any_split = self._fetch(asset.ticker, listed_on)
            result = self._store(asset, run_id, price_source.id, action_source.id, bars, splits, listed_on, any_split)
            result = result.model_copy(update={"warnings": (*warnings, *result.warnings)})
        except Exception as error:
            self._runs.finish(run_id, "failed", str(error))
            raise
        self._runs.finish(run_id, "succeeded")
        return result

    def _source(self, provider: str) -> Source:
        source = self._sources.get_by_provider(provider)
        if source is None:
            raise LookupError(f"unknown source {provider!r}")
        return source

    def _listing_date(self, asset: Asset | AssetInfo) -> date | None:
        if isinstance(asset, AssetInfo) or asset.listed_on is not None:
            return asset.listed_on
        info = self._directory.lookup(asset.ticker)
        return info.listed_on if info else None

    def _fetch(self, ticker: str, listed_on: date | None) -> tuple[list[PriceRecord], list[CorporateAction], bool]:
        today = self._clock().astimezone(NEW_YORK).date()
        start = max(today - HISTORY, listed_on) if listed_on else today - HISTORY
        request = FetchRequest(ticker=ticker, start=start, end=today - timedelta(days=1))
        bars = []
        if request.start <= request.end:
            bars = [bar for bar in self._price_provider.fetch_prices(request) if bar.trade_date < today]
        for bar in bars:
            _check_session_date(bar.trade_date, request.start)
        splits = list(self._action_provider.fetch_actions(ticker))
        return bars, [split for split in splits if not listed_on or split.ex_date >= listed_on], bool(splits)

    def _store(
        self, asset: Asset | AssetInfo, run_id: int, price_source_id: int, action_source_id: int,
        bars: list[PriceRecord], splits: list[CorporateAction], listed_on: date | None, any_split: bool,
    ) -> SyncResult:
        warnings = [] if bars else ["no prices returned"]
        deleted = prices_deleted = 0
        with self._transaction():
            if isinstance(asset, AssetInfo):
                asset = self._assets.create(asset)
            elif asset.listed_on is None and listed_on is not None:
                self._assets.set_listed_on(asset.id, listed_on)
            prices = Counter(self._prices.upsert(asset.id, price_source_id, bar) for bar in bars)
            if listed_on:
                prices_deleted = self._prices.delete_before(asset.id, listed_on)
            # An empty keep list would delete every split, so an empty answer never deletes anything.
            if splits:
                keep = [split.ex_date for split in splits]
                deleted = self._actions.delete_missing(asset.id, action_source_id, keep)
            elif not any_split and self._actions.count(asset.id, action_source_id):
                warnings.append("no splits returned, existing ones kept")
            if listed_on:
                deleted += self._actions.delete_before(asset.id, listed_on)
            actions = Counter(self._actions.upsert(asset.id, action_source_id, split) for split in splits)
        if listed_on is None:
            warnings.append("no listing date")
        return SyncResult(
            ticker=asset.ticker, run_id=run_id, prices_inserted=prices["inserted"], prices_updated=prices["updated"],
            actions_inserted=actions["inserted"], actions_updated=actions["updated"], actions_deleted=deleted,
            prices_deleted=prices_deleted, warnings=tuple(warnings),
        )
