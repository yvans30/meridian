import re
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest
from helpers import add_fact, add_split, add_stock, add_values
from testcontainers.community.postgres import PostgresContainer

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "db" / "migrations"
UP_SECTION = re.compile(r"-- migrate:up\n(.*?)(?:-- migrate:down|\Z)", re.S)


def apply_migrations(conn):
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        conn.execute(UP_SECTION.search(path.read_text()).group(1))


@pytest.fixture(scope="session")
def dsn():
    with PostgresContainer("postgres:16") as pg:
        host, port = pg.get_container_host_ip(), pg.get_exposed_port(5432)
        yield f"postgresql://{pg.username}:{pg.password}@{host}:{port}/{pg.dbname}"


@pytest.fixture(scope="session")
def migrated_dsn(dsn):
    with psycopg.connect(dsn, autocommit=True) as conn:
        apply_migrations(conn)
    return dsn


@pytest.fixture
def conn(migrated_dsn):
    with psycopg.connect(migrated_dsn) as connection:
        yield connection
        connection.rollback()


@pytest.fixture
def ref(conn):
    def insert(sql):
        return conn.execute(sql).fetchone()[0]

    source = insert("insert into sources (provider, name) values ('test', 'Test source') returning id")
    asset = insert("insert into assets (ticker, name, asset_type) values ('TST', 'Test asset', 'RATE') returning id")
    metric = insert(
        "insert into metrics (code, name, category, unit, kind, nature, aggregation_method) "
        "values ('TEST_METRIC', 'Test metric', 'Macro', 'percent', 'raw', 'flow', 'LAST') returning id"
    )
    return SimpleNamespace(source=source, asset=asset, metric=metric)


@pytest.fixture
def zza(conn):
    bars = {"2025-10-30": ("990", "100"), "2025-10-31": ("1000", "100"), "2025-11-14": ("1100", "200"),
            "2025-11-17": ("121", "3000"), "2025-11-28": ("120", "1000")}
    asset_id = add_stock(conn, "ZZA", bars)
    add_split(conn, asset_id, "2025-11-17", 10)
    return asset_id


@pytest.fixture
def market(conn, zza):
    add_stock(conn, "SPY", {"2025-10-31": ("500", "1"), "2025-11-28": ("510", "1")})
    for ticker, metric, start, end, value in [
        ("US_FED_FUNDS", "FED_FUNDS", "2025-10-01", "2025-10-31", "4.09"),
        ("US_FED_FUNDS", "FED_FUNDS", "2025-11-01", "2025-11-30", "3.88"),
        ("US10Y", "US10Y", None, "2025-10-31", "4.10"), ("US10Y", "US10Y", None, "2025-11-28", "4.02"),
        ("US_CPI_NSA", "CPI", "2024-09-01", "2024-09-30", "300"),
        ("US_CPI_NSA", "CPI", "2025-09-01", "2025-09-30", "306"),
        ("US_CPI_NSA", "CPI", "2024-11-01", "2024-11-30", "300"),
        ("US_CPI_NSA", "CPI", "2025-11-01", "2025-11-30", "309"),
        ("US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-09-01", "2025-09-30", "4.4"),
    ]:
        add_values(conn, ticker, metric, start, end, [value])


@pytest.fixture
def facts(conn, market):
    conn.execute("insert into asset_fiscal_calendar select id, '0930' from assets where ticker = 'ZZA'")
    for code, quarter, nine_months, year in [("REVENUE", 100, 270, 400), ("EPS_DILUTED", 3, 9, 12),
                                             ("OPERATING_INCOME", 20, 60, 100)]:
        add_fact(conn, "ZZA", code, "2025-04-01", "2025-06-30", quarter, "2025-07-25")
        add_fact(conn, "ZZA", code, "2024-10-01", "2025-06-30", nine_months, "2025-07-25")
        add_fact(conn, "ZZA", code, "2024-10-01", "2025-09-30", year, "2025-11-05")
    add_fact(conn, "ZZA", "OPERATING_CASH", "2025-07-01", "2025-09-30", 200, "2025-11-05")
    add_fact(conn, "ZZA", "CAPEX", "2025-07-01", "2025-09-30", 50, "2025-11-05")
