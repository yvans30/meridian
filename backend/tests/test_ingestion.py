from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from meridian.domain.models import FetchRequest, NormalizedRecord
from meridian.ingestion.service import IngestionService, UnknownReference
from meridian.repositories.postgres import (
    PostgresAssetRepository, PostgresIngestionRunRepository, PostgresMetricRepository,
    PostgresObservationRepository, PostgresSourceRepository,
)

UTC = timezone.utc
NOW = datetime(2026, 10, 16, 12, tzinfo=UTC)
REQUEST = FetchRequest(ticker="TST")


class FakeProvider:
    name = "test"
    publishes_exact_dates = True

    def __init__(self, records):
        self.records = records

    def fetch(self, request):
        return iter(self.records)


class FailingProvider(FakeProvider):
    def fetch(self, request):
        yield self.records[0]
        raise RuntimeError("source unavailable")


def make_service(conn, now=NOW):
    return IngestionService(
        PostgresAssetRepository(conn), PostgresMetricRepository(conn), PostgresSourceRepository(conn),
        PostgresObservationRepository(conn), PostgresIngestionRunRepository(conn), clock=lambda: now,
    )


def rec(value, published_at, ticker="TST"):
    return NormalizedRecord(asset_ticker=ticker, metric_code="TEST_METRIC", period_start=date(2024, 1, 1),
                            period_end=date(2024, 3, 31), value=value, published_at=published_at)


def at(month, day):
    return datetime(2024, month, day, tzinfo=UTC)


def vintages(conn):
    sql = "select value, published_at_source, revision_number from observation_vintages order by revision_number"
    return conn.execute(sql).fetchall()


def last_run(conn):
    return conn.execute("select status, error from ingestion_runs order by id desc limit 1").fetchone()


def test_first_run_stores_source_dated_vintages(conn, ref):
    result = make_service(conn).run(FakeProvider([rec("100", at(4, 25)), rec("110", at(5, 30))]), REQUEST)
    assert (result.inserted, result.skipped) == (2, 0)
    assert vintages(conn) == [(Decimal("100"), "source", 0), (Decimal("110"), "source", 1)]
    assert last_run(conn) == ("succeeded", None)


def test_second_identical_run_adds_nothing(conn, ref):
    provider = FakeProvider([rec("100", at(4, 25)), rec("110", at(5, 30))])
    make_service(conn).run(provider, REQUEST)
    result = make_service(conn).run(provider, REQUEST)
    assert (result.inserted, result.skipped) == (0, 2)
    assert len(vintages(conn)) == 2


def test_a_new_revision_adds_exactly_one_vintage(conn, ref):
    make_service(conn).run(FakeProvider([rec("100", at(4, 25))]), REQUEST)
    result = make_service(conn).run(FakeProvider([rec("100", at(4, 25)), rec("110", at(5, 30))]), REQUEST)
    assert (result.inserted, result.skipped) == (1, 1)
    assert vintages(conn)[-1] == (Decimal("110"), "source", 1)


def test_records_are_ordered_by_publication_before_numbering(conn, ref):
    make_service(conn).run(FakeProvider([rec("110", at(5, 30)), rec("100", at(4, 25))]), REQUEST)
    assert [row[0] for row in vintages(conn)] == [Decimal("100"), Decimal("110")]


def test_a_record_without_publication_date_is_stored_as_collected(conn, ref):
    make_service(conn).run(FakeProvider([rec("100", None)]), REQUEST)
    row = conn.execute("select published_at, published_at_source from observation_vintages").fetchone()
    assert row == (NOW, "collected")


def test_collected_value_is_only_stored_again_when_it_changes(conn, ref):
    make_service(conn).run(FakeProvider([rec("100", None)]), REQUEST)
    same = make_service(conn, datetime(2026, 10, 17, tzinfo=UTC)).run(FakeProvider([rec("100", None)]), REQUEST)
    changed = make_service(conn, datetime(2026, 10, 18, tzinfo=UTC)).run(FakeProvider([rec("105", None)]), REQUEST)
    assert (same.inserted, changed.inserted) == (0, 1)
    assert [row[0] for row in vintages(conn)] == [Decimal("100"), Decimal("105")]


def test_unknown_ticker_fails_the_whole_batch_and_records_the_error(conn, ref):
    provider = FakeProvider([rec("100", at(4, 25)), rec("1", at(5, 30), ticker="NOPE")])
    with pytest.raises(UnknownReference):
        make_service(conn).run(provider, REQUEST)
    assert vintages(conn) == []
    assert conn.execute("select count(*) from observations").fetchone()[0] == 0
    status, error = last_run(conn)
    assert status == "failed" and "NOPE" in error


def test_a_provider_error_midway_leaves_no_partial_data(conn, ref):
    with pytest.raises(RuntimeError):
        make_service(conn).run(FailingProvider([rec("100", at(4, 25))]), REQUEST)
    assert vintages(conn) == []
    assert last_run(conn) == ("failed", "source unavailable")


def test_an_empty_provider_response_succeeds_with_nothing_inserted(conn, ref):
    result = make_service(conn).run(FakeProvider([]), REQUEST)
    assert (result.inserted, result.skipped) == (0, 0)
    assert last_run(conn) == ("succeeded", None)


def test_unknown_source_is_rejected_before_any_run_is_created(conn, ref):
    provider = FakeProvider([])
    provider.name = "ghost"
    with pytest.raises(UnknownReference):
        make_service(conn).run(provider, REQUEST)
    assert conn.execute("select count(*) from ingestion_runs").fetchone()[0] == 0
