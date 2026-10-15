import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx

from meridian.domain.models import AsOfQuery, FetchRequest
from meridian.providers.fred import FredProvider
from meridian.repositories.postgres import PostgresObservationRepository
from meridian.wiring import build_ingestion_service

UTC = timezone.utc
FIXTURE = Path(__file__).parent / "fixtures" / "fred_gdpc1_synthetic.json"


def fred_provider():
    payload = json.loads(FIXTURE.read_text())
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload)))
    return FredProvider(api_key="secret", client=client)


def values_as_of(conn, year, month, day):
    query = AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(year, month, day, tzinfo=UTC))
    return [(v.period_end.isoformat(), v.value) for v in PostgresObservationRepository(conn).as_of(query)]


def test_gdp_gives_a_different_answer_depending_on_the_as_of_date(conn):
    service = build_ingestion_service(conn)
    result = service.run(fred_provider(), FetchRequest(ticker="US_GDP"))
    assert (result.inserted, result.skipped) == (4, 0)
    assert values_as_of(conn, 2024, 3, 1) == []
    assert values_as_of(conn, 2024, 5, 1) == [("2024-03-31", Decimal("22000.123456789"))]
    assert values_as_of(conn, 2024, 6, 1) == [("2024-03-31", Decimal("22100.5"))]
    latest = [("2024-03-31", Decimal("22150.25")), ("2024-06-30", Decimal("22300.0"))]
    assert values_as_of(conn, 2024, 7, 30) == latest


def test_running_the_same_ingestion_twice_changes_nothing(conn):
    service = build_ingestion_service(conn)
    service.run(fred_provider(), FetchRequest(ticker="US_GDP"))
    again = service.run(fred_provider(), FetchRequest(ticker="US_GDP"))
    assert (again.inserted, again.skipped) == (0, 4)
    assert conn.execute("select count(*) from observation_vintages").fetchone()[0] == 4
