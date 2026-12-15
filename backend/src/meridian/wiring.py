from collections.abc import Callable
from datetime import UTC, datetime

import psycopg

from meridian.ingestion.service import IngestionService
from meridian.prices.service import PriceService
from meridian.providers.massive import MassiveProvider
from meridian.repositories.postgres import (
    PostgresAssetRepository, PostgresCorporateActionRepository, PostgresIngestionRunRepository,
    PostgresMetricRepository, PostgresObservationRepository, PostgresPriceRepository, PostgresSourceRepository,
)


def build_ingestion_service(
    conn: psycopg.Connection, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
) -> IngestionService:
    return IngestionService(
        PostgresAssetRepository(conn), PostgresMetricRepository(conn), PostgresSourceRepository(conn),
        PostgresObservationRepository(conn), PostgresIngestionRunRepository(conn), clock,
    )


def build_price_service(
    conn: psycopg.Connection, provider: MassiveProvider, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
) -> PriceService:
    return PriceService(
        PostgresAssetRepository(conn), PostgresSourceRepository(conn), PostgresPriceRepository(conn),
        PostgresCorporateActionRepository(conn), PostgresIngestionRunRepository(conn), provider, provider, provider,
        conn.transaction, clock,
    )
