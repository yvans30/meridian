import re
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest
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
