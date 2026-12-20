from datetime import date, datetime
from decimal import Decimal

import psycopg
from psycopg.rows import dict_row

from meridian.domain.models import (
    AsOfQuery, AsOfValue, Asset, AssetInfo, CorporateAction, Metric, Observation, Outcome, PriceRecord,
    PublishedAtSource, Source, Vintage,
)
from meridian.sql_loader import load_sql


def _rows(conn: psycopg.Connection, name: str, params: dict) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(load_sql(name), params)
        return cursor.fetchall()


def _one(conn: psycopg.Connection, name: str, params: dict) -> dict | None:
    rows = _rows(conn, name, params)
    return rows[0] if rows else None


def _upsert(conn: psycopg.Connection, name: str, params: dict) -> Outcome:
    row = _one(conn, name, params)
    if row is None:
        return "unchanged"
    return "inserted" if row["inserted"] else "updated"


class PostgresAssetRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def get_by_ticker(self, ticker: str) -> Asset | None:
        row = _one(self._conn, "asset_by_ticker", {"ticker": ticker})
        return Asset(**row) if row else None

    def create(self, info: AssetInfo) -> Asset:
        return Asset(**_one(self._conn, "asset_create", info.model_dump()))

    def list_tracked(self) -> list[Asset]:
        return [Asset(**row) for row in _rows(self._conn, "asset_tracked", {})]

    def set_listed_on(self, asset_id: int, day: date) -> None:
        self._conn.execute(load_sql("asset_set_listed_on"), {"asset_id": asset_id, "day": day})


class PostgresMetricRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def get_by_code(self, code: str) -> Metric | None:
        row = _one(self._conn, "metric_by_code", {"code": code})
        return Metric(**row) if row else None


class PostgresSourceRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def get_by_provider(self, provider: str) -> Source | None:
        row = _one(self._conn, "source_by_provider", {"provider": provider})
        return Source(**row) if row else None


class PostgresCompanyRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def cik(self, ticker: str) -> int | None:
        row = self._conn.execute(load_sql("company_cik"), {"ticker": ticker}).fetchone()
        return row[0] if row else None

    def save_cik(self, ticker: str, cik: int) -> None:
        self._conn.execute(load_sql("company_save_cik"), {"ticker": ticker, "cik": cik})

    def save_fiscal_year_end(self, ticker: str, mmdd: str) -> None:
        self._conn.execute(load_sql("company_save_fiscal_year_end"), {"ticker": ticker, "fiscal_year_end": mmdd})


class PostgresPriceRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def upsert(self, asset_id: int, source_id: int, record: PriceRecord) -> Outcome:
        params = {"asset_id": asset_id, "source_id": source_id, **record.model_dump()}
        return _upsert(self._conn, "price_upsert", params)

    def delete_before(self, asset_id: int, day: date) -> int:
        return self._conn.execute(load_sql("price_delete_before"), {"asset_id": asset_id, "day": day}).rowcount


class PostgresCorporateActionRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def upsert(self, asset_id: int, source_id: int, action: CorporateAction) -> Outcome:
        params = {"asset_id": asset_id, "source_id": source_id, **action.model_dump()}
        return _upsert(self._conn, "action_upsert", params)

    def delete_missing(self, asset_id: int, source_id: int, keep: list[date]) -> int:
        params = {"asset_id": asset_id, "source_id": source_id, "keep": keep}
        return self._conn.execute(load_sql("action_delete_missing"), params).rowcount

    def count(self, asset_id: int, source_id: int) -> int:
        return _one(self._conn, "action_count", {"asset_id": asset_id, "source_id": source_id})["total"]

    def delete_before(self, asset_id: int, day: date) -> int:
        return self._conn.execute(load_sql("action_delete_before"), {"asset_id": asset_id, "day": day}).rowcount


class PostgresObservationRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def transaction(self):
        return self._conn.transaction()

    def get_or_create(
        self, asset_id: int, metric_id: int, source_id: int, period_start: date | None, period_end: date
    ) -> Observation:
        params = {"asset_id": asset_id, "metric_id": metric_id, "source_id": source_id,
                  "period_start": period_start, "period_end": period_end}
        row = _one(self._conn, "observation_get_or_create", params)
        if row is None:
            raise RuntimeError("observation vanished between insert and select; run the ingestion again")
        return Observation(**row)

    def latest_vintage(self, observation_id: int) -> Vintage | None:
        row = _one(self._conn, "vintage_latest", {"observation_id": observation_id})
        return Vintage(**row) if row else None

    def vintage_exists(self, observation_id: int, published_at: datetime) -> bool:
        params = {"observation_id": observation_id, "published_at": published_at}
        return _one(self._conn, "vintage_exists", params)["present"]

    def add_vintage(
        self, observation_id: int, value: Decimal, published_at: datetime, published_at_source: PublishedAtSource
    ) -> Vintage:
        params = {"observation_id": observation_id, "value": value, "published_at": published_at,
                  "published_at_source": published_at_source}
        return Vintage(**_one(self._conn, "vintage_add", params))

    def as_of(self, query: AsOfQuery) -> list[AsOfValue]:
        params = {"ticker": query.ticker, "metric_code": query.metric_code, "as_of": query.as_of,
                  "soft": query.mode == "soft"}
        return [AsOfValue(**row) for row in _rows(self._conn, "as_of", params)]


class PostgresIngestionRunRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def start(self, source_id: int, scope: str) -> int:
        return _one(self._conn, "run_start", {"source_id": source_id, "scope": scope})["id"]

    def finish(self, run_id: int, status: str, error: str | None = None) -> None:
        self._conn.execute(load_sql("run_finish"), {"run_id": run_id, "status": status, "error": error})
