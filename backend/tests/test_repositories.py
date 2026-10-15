from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from meridian.repositories.postgres import (
    PostgresAssetRepository, PostgresIngestionRunRepository, PostgresMetricRepository,
    PostgresObservationRepository, PostgresSourceRepository,
)

UTC = timezone.utc


def at(month, day):
    return datetime(2024, month, day, tzinfo=UTC)


def observation(conn, ref, period_start=date(2024, 1, 1), period_end=date(2024, 3, 31)):
    repo = PostgresObservationRepository(conn)
    return repo, repo.get_or_create(ref.asset, ref.metric, ref.source, period_start, period_end)


def test_catalog_lookups_return_none_when_unknown(conn):
    assert PostgresAssetRepository(conn).get_by_ticker("NOPE") is None
    assert PostgresMetricRepository(conn).get_by_code("NOPE") is None
    assert PostgresSourceRepository(conn).get_by_provider("nope") is None


def test_catalog_lookups_return_domain_objects(conn, ref):
    assert PostgresAssetRepository(conn).get_by_ticker("TST").id == ref.asset
    assert PostgresMetricRepository(conn).get_by_code("TEST_METRIC").id == ref.metric
    assert PostgresSourceRepository(conn).get_by_provider("test").id == ref.source


def test_get_or_create_is_idempotent(conn, ref):
    repo, first = observation(conn, ref)
    assert repo.get_or_create(ref.asset, ref.metric, ref.source, date(2024, 1, 1), date(2024, 3, 31)) == first


def test_get_or_create_keeps_a_single_stock_observation(conn, ref):
    repo, first = observation(conn, ref, None, date(2024, 1, 31))
    second = repo.get_or_create(ref.asset, ref.metric, ref.source, None, date(2024, 1, 31))
    assert second.id == first.id
    assert conn.execute("select count(*) from observations").fetchone()[0] == 1


def test_add_vintage_numbers_revisions_from_zero(conn, ref):
    repo, obs = observation(conn, ref)
    revisions = [repo.add_vintage(obs.id, Decimal(v), at(4, day), "source").revision_number
                 for v, day in [("1", 1), ("2", 2), ("3", 3)]]
    assert revisions == [0, 1, 2]


def test_latest_vintage_is_the_most_recent_one(conn, ref):
    repo, obs = observation(conn, ref)
    assert repo.latest_vintage(obs.id) is None
    repo.add_vintage(obs.id, Decimal("1"), at(4, 1), "source")
    repo.add_vintage(obs.id, Decimal("2"), at(4, 2), "collected")
    latest = repo.latest_vintage(obs.id)
    assert (latest.value, latest.published_at_source, latest.revision_number) == (Decimal("2"), "collected", 1)


def test_vintage_exists_matches_on_published_at(conn, ref):
    repo, obs = observation(conn, ref)
    repo.add_vintage(obs.id, Decimal("1"), at(4, 1), "source")
    assert repo.vintage_exists(obs.id, at(4, 1)) is True
    assert repo.vintage_exists(obs.id, at(4, 2)) is False


def test_run_lifecycle(conn, ref):
    runs = PostgresIngestionRunRepository(conn)
    run_id = runs.start(ref.source, "TST 2024")
    assert conn.execute("select status from ingestion_runs where id = %s", [run_id]).fetchone()[0] == "running"
    runs.finish(run_id, "failed", "boom")
    row = conn.execute("select status, error, finished_at is not null from ingestion_runs where id = %s", [run_id])
    assert row.fetchone() == ("failed", "boom", True)


def test_get_or_create_explains_a_vanished_observation(monkeypatch):
    monkeypatch.setattr("meridian.repositories.postgres._one", lambda conn, name, params: None)
    with pytest.raises(RuntimeError, match="run the ingestion again"):
        PostgresObservationRepository(None).get_or_create(1, 2, 3, None, date(2024, 3, 31))
