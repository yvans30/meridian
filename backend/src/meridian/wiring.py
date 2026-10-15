from collections.abc import Callable
from datetime import UTC, datetime

import psycopg

from meridian.ingestion.service import IngestionService
from meridian.repositories.postgres import (
    PostgresAssetRepository, PostgresIngestionRunRepository, PostgresMetricRepository,
    PostgresObservationRepository, PostgresSourceRepository,
)


def build_ingestion_service(
    conn: psycopg.Connection, clock: Callable[[], datetime] = lambda: datetime.now(UTC)
) -> IngestionService:
    return IngestionService(
        PostgresAssetRepository(conn), PostgresMetricRepository(conn), PostgresSourceRepository(conn),
        PostgresObservationRepository(conn), PostgresIngestionRunRepository(conn), clock,
    )
