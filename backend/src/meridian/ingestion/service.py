from collections.abc import Callable
from datetime import datetime

from meridian.domain.models import FetchRequest, IngestionResult, NormalizedRecord
from meridian.providers.base import ObservationProvider
from meridian.repositories.ports import (
    AssetRepository, IngestionRunRepository, MetricRepository, ObservationRepository, SourceRepository,
)


class UnknownReference(Exception):
    pass


class IngestionService:
    def __init__(
        self, assets: AssetRepository, metrics: MetricRepository, sources: SourceRepository,
        observations: ObservationRepository, runs: IngestionRunRepository, clock: Callable[[], datetime],
    ):
        self._assets, self._metrics, self._sources = assets, metrics, sources
        self._observations, self._runs, self._clock = observations, runs, clock
        self._asset_ids: dict[str, int] = {}
        self._metric_ids: dict[str, int] = {}

    def run(self, provider: ObservationProvider, request: FetchRequest) -> IngestionResult:
        source = self._sources.get_by_provider(provider.name)
        if source is None:
            raise UnknownReference(f"source {provider.name!r}")
        self._asset_ids.clear()
        self._metric_ids.clear()
        run_id = self._runs.start(source.id, f"{request.ticker} {request.start or ''}..{request.end or ''}")
        try:
            inserted, skipped = self._ingest(provider, request, source.id)
        except Exception as error:
            self._runs.finish(run_id, "failed", str(error))
            raise
        self._runs.finish(run_id, "succeeded")
        return IngestionResult(run_id=run_id, inserted=inserted, skipped=skipped)

    def _ingest(self, provider: ObservationProvider, request: FetchRequest, source_id: int) -> tuple[int, int]:
        now = self._clock()
        records = sorted(provider.fetch(request), key=lambda record: record.published_at or now)
        inserted = skipped = 0
        with self._observations.transaction():
            for record in records:
                if self._store(record, source_id, now):
                    inserted += 1
                else:
                    skipped += 1
        return inserted, skipped

    def _store(self, record: NormalizedRecord, source_id: int, now: datetime) -> bool:
        observation = self._observations.get_or_create(
            self._asset_id(record.asset_ticker), self._metric_id(record.metric_code), source_id,
            record.period_start, record.period_end,
        )
        if record.published_at is not None:
            if self._observations.vintage_exists(observation.id, record.published_at):
                return False
            self._observations.add_vintage(observation.id, record.value, record.published_at, "source")
            return True
        latest = self._observations.latest_vintage(observation.id)
        if latest is not None and latest.value == record.value:
            return False
        self._observations.add_vintage(observation.id, record.value, now, "collected")
        return True

    def _asset_id(self, ticker: str) -> int:
        if ticker not in self._asset_ids:
            asset = self._assets.get_by_ticker(ticker)
            if asset is None:
                raise UnknownReference(f"asset {ticker!r}")
            self._asset_ids[ticker] = asset.id
        return self._asset_ids[ticker]

    def _metric_id(self, code: str) -> int:
        if code not in self._metric_ids:
            metric = self._metrics.get_by_code(code)
            if metric is None:
                raise UnknownReference(f"metric {code!r}")
            self._metric_ids[code] = metric.id
        return self._metric_ids[code]
