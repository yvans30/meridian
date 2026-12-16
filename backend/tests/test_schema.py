from datetime import date, datetime, timezone
from decimal import Decimal

import psycopg
import pytest

UTC = timezone.utc
OBSERVATION_SQL = (
    "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
    "values (%s, %s, %s, %s, %s) returning id"
)
VINTAGE_SQL = (
    "insert into observation_vintages (observation_id, value, published_at, published_at_source, revision_number) "
    "values (%s, %s, %s, %s, %s)"
)


def add_observation(conn, ref, period_start, period_end):
    return conn.execute(OBSERVATION_SQL, [ref.asset, ref.metric, ref.source, period_start, period_end]).fetchone()[0]


def add_vintage(conn, observation_id, value="1", published_at=None, source="source", revision=0):
    published_at = published_at or datetime(2024, 1, 1, tzinfo=UTC)
    conn.execute(VINTAGE_SQL, [observation_id, Decimal(value), published_at, source, revision])


def test_stock_observation_with_null_period_start_cannot_be_duplicated(conn, ref):
    add_observation(conn, ref, None, date(2024, 1, 31))
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_observation(conn, ref, None, date(2024, 1, 31))


def test_period_start_after_period_end_is_rejected(conn, ref):
    with pytest.raises(psycopg.errors.CheckViolation):
        add_observation(conn, ref, date(2024, 2, 1), date(2024, 1, 31))


def test_vintage_cannot_reuse_a_published_at(conn, ref):
    observation_id = add_observation(conn, ref, None, date(2024, 1, 31))
    add_vintage(conn, observation_id, revision=0)
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_vintage(conn, observation_id, revision=1)


def test_vintage_cannot_reuse_a_revision_number(conn, ref):
    observation_id = add_observation(conn, ref, None, date(2024, 1, 31))
    add_vintage(conn, observation_id, published_at=datetime(2024, 1, 1, tzinfo=UTC), revision=0)
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_vintage(conn, observation_id, published_at=datetime(2024, 2, 1, tzinfo=UTC), revision=0)


def test_unknown_published_at_source_is_rejected(conn, ref):
    observation_id = add_observation(conn, ref, None, date(2024, 1, 31))
    with pytest.raises(psycopg.errors.CheckViolation):
        add_vintage(conn, observation_id, source="guess")


def test_vintage_is_append_only(conn, ref):
    observation_id = add_observation(conn, ref, None, date(2024, 1, 31))
    add_vintage(conn, observation_id)
    with pytest.raises(psycopg.errors.RaiseException):
        conn.execute("update observation_vintages set value = 2")


def test_the_unadjusted_price_index_asset_is_seeded(conn):
    assert conn.execute("select asset_type from assets where ticker = 'US_CPI_NSA'").fetchone() == (
        "ECONOMIC_INDICATOR",)
