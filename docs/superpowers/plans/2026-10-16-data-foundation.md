# Data Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the bitemporal data foundation of Meridian: PostgreSQL schema, unified view, as-of queries, provider interface, idempotent ingestion and a first FRED provider.

**Architecture:** Providers translate external sources into `NormalizedRecord`s and never touch the database. An ingestion service is the only writer: it stores observations and append-only vintages through psycopg 3 repositories whose SQL lives in files. Reads go through the `v_observations` view (prices + vintages) and an as-of query with a strict and a soft mode. Everything is tested on a real throwaway PostgreSQL.

**Tech Stack:** Python 3.12, PostgreSQL 16, psycopg 3, Pydantic 2, httpx, dbmate (migrations), pytest, testcontainers, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-10-16-data-foundation-design.md` (decisions D1 to D13 in `docs/DECISIONS.md`, schema diagram in `docs/diagrams/data-model.md`).

## Global Constraints

- PostgreSQL 16 and Python 3.12. No ORM (D12). SQL lives in files: migrations in `db/migrations/`, queries in `backend/src/meridian/sql/`.
- `observations` is unique on `(asset_id, metric_id, source_id, period_start, period_end)` with `NULLS NOT DISTINCT`.
- Vintages are append-only: a revision is a new row, never an `UPDATE`.
- For a price, `published_at` is the end of `trade_date` in UTC, `published_at_source` is `source`, `revision_number` is 0.
- Tests run on a real PostgreSQL: one container per test session, one rolled-back transaction per test (D11). Docker must be running.
- The FRED API key is read from the environment and never committed.
- Code style (important to the user): comments are rare, short and only when needed; fill each line up to the ruler at column 120 and only then wrap, never one argument or element per line when it fits. Do not add an auto-formatter that explodes arguments one per line (no black, no `ruff format`). Lint only.
- Names, code and commit messages are in English; documents are in French.
- Commit messages are plain conventional commits written as the user would write them: no mention of any AI assistant and no co-author or session trailers (explicit user instruction).
- When a structure changes, update `docs/diagrams/data-model.md` in the same commit.

## Review Focus

- A FRED value of `"."` (missing) must be skipped, never parsed as a number or stored as zero. Pinned in Task 8.
- Observations that already existed in the earliest recorded vintage carry that earliest date as `published_at`; strict as-of before that date must return nothing, not an error and not a wrong value. Pinned in Task 6.
- A failure halfway through a batch (unknown ticker, provider error) must leave no partial data and must leave a `failed` run with the error text. Pinned in Task 7.
- A stock observation (`period_start` null) inserted twice must stay a single observation. Pinned in Tasks 2 and 5.
- A naive (timezone-less) datetime from a provider must be rejected, not silently read as UTC. Pinned in Task 4.

## File Structure

```
meridian/
  .gitignore  .env.example  docker-compose.yml  README.md
  db/migrations/
    20261016000001_create_schema.sql
    20261016000002_create_v_observations.sql
    20261016000003_seed_reference_data.sql
  backend/
    pyproject.toml
    src/meridian/
      sql_loader.py                  load_sql(name)
      domain/models.py               pydantic domain types
      providers/base.py              Provider protocol
      providers/fred.py              FredProvider
      repositories/ports.py          repository protocols
      repositories/postgres.py       psycopg implementations
      ingestion/service.py           IngestionService
      wiring.py                      build_ingestion_service
      ingest.py                      CLI entry point
      sql/*.sql                      one file per query
    tests/
      conftest.py  helpers.py  fixtures/fred_gdpc1_synthetic.json
      test_database_fixture.py  test_schema.py  test_view.py  test_domain.py
      test_repositories.py  test_asof.py  test_ingestion.py  test_fred_provider.py
      test_end_to_end.py  test_ingest_cli.py
```

All `pytest` commands run from `backend/` with the virtualenv active.

---

### Task 1: Project scaffolding and test database fixture

**Files:**
- Create: `.gitignore`, `.env.example`, `docker-compose.yml`, `README.md`
- Create: `backend/pyproject.toml`, `backend/src/meridian/__init__.py`
- Create: `backend/tests/conftest.py`, `backend/tests/test_database_fixture.py`

**Interfaces:**
- Produces (conftest fixtures): `dsn` (session, str), `migrated_dsn` (session, str), `conn` (function, non-autocommit `psycopg.Connection`, rolled back after each test), `apply_migrations(conn)` helper.

- [ ] **Step 1: Check prerequisites and create the virtualenv**

Run: `python3 --version && docker --version && docker info --format '{{.ServerVersion}}'`
Expected: Python 3.12 or newer and a running Docker daemon. If Python is older: `brew install python@3.12` and use `python3.12` below.

Create `backend/pyproject.toml`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "meridian"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["psycopg[binary]>=3.2", "pydantic>=2.7", "httpx>=0.27"]

[project.optional-dependencies]
dev = ["pytest>=8", "testcontainers[postgres]>=4.8", "ruff>=0.6"]

[tool.hatch.build.targets.wheel]
packages = ["src/meridian"]

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 120

[tool.ruff.lint]
select = ["E", "F"]
```

Create the empty file `backend/src/meridian/__init__.py`, then:

Run: `python3 -m venv backend/.venv && source backend/.venv/bin/activate && pip install -e "backend[dev]"`
Expected: installs without error.

- [ ] **Step 2: Write the failing test**

Create `backend/tests/test_database_fixture.py`:

```python
def test_database_is_postgres_16(conn):
    assert conn.execute("show server_version_num").fetchone()[0].startswith("16")
```

- [ ] **Step 3: Run it to verify it fails**

Run: `cd backend && pytest tests/test_database_fixture.py -v`
Expected: FAIL with `fixture 'conn' not found`.

- [ ] **Step 4: Write the fixtures**

Create `backend/tests/conftest.py`:

```python
import re
from pathlib import Path

import psycopg
import pytest
from testcontainers.postgres import PostgresContainer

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
```

The helper reads the `-- migrate:up` section of the same files dbmate applies in production, so tests exercise the real SQL without needing the dbmate binary.

- [ ] **Step 5: Run the test to verify it passes**

Run: `cd backend && pytest tests/test_database_fixture.py -v`
Expected: PASS (the first run pulls the `postgres:16` image).

- [ ] **Step 6: Add the dev environment files**

Create `docker-compose.yml`:

```yaml
services:
  db:
    image: postgres:16
    environment: {POSTGRES_USER: meridian, POSTGRES_PASSWORD: meridian, POSTGRES_DB: meridian}
    ports: ["5432:5432"]
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck: {test: ["CMD-SHELL", "pg_isready -U meridian"], interval: 5s, retries: 10}
volumes:
  pgdata:
```

Create `.env.example`:

```
DATABASE_URL=postgres://meridian:meridian@localhost:5432/meridian?sslmode=disable
DBMATE_MIGRATIONS_DIR=db/migrations
DBMATE_NO_DUMP_SCHEMA=true
FRED_API_KEY=
```

Create `.gitignore`:

```
.env
.venv/
__pycache__/
*.egg-info/
.pytest_cache/
.ruff_cache/
```

Create `README.md`:

````markdown
# Meridian

Matrice métriques × temps pour explorer un actif financier. Voir `CLAUDE.md` et `docs/STATUS.md`.

## Démarrage

```bash
brew install dbmate
cp .env.example .env                  # puis renseigner FRED_API_KEY
docker compose up -d db
dbmate up
python3 -m venv backend/.venv && source backend/.venv/bin/activate
pip install -e "backend[dev]"
cd backend && pytest                  # Docker doit tourner
ruff check .                          # lint seulement, pas de formateur automatique
```
````

- [ ] **Step 7: Lint and commit**

Run: `cd backend && ruff check .`
Expected: `All checks passed!`

```bash
git add .gitignore .env.example docker-compose.yml README.md backend
git commit -m "chore: scaffold backend project and throwaway postgres test fixture"
```

---

### Task 2: Core schema migration

**Files:**
- Create: `db/migrations/20261016000001_create_schema.sql`
- Modify: `backend/tests/conftest.py` (add the `ref` fixture)
- Test: `backend/tests/test_schema.py`

**Interfaces:**
- Consumes: `conn`, `apply_migrations` from Task 1.
- Produces: tables `sources`, `assets`, `metrics`, `prices`, `observations`, `observation_vintages`, `ingestion_runs`; trigger `observation_vintages_no_update`; fixture `ref` returning `SimpleNamespace(source, asset, metric)` (ids of a source with provider `test`, an asset with ticker `TST` of type `RATE`, and a raw flow metric `TEST_METRIC`).

- [ ] **Step 1: Add the `ref` fixture**

Append to `backend/tests/conftest.py` (and add `from types import SimpleNamespace` to the imports):

```python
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
```

- [ ] **Step 2: Write the failing tests**

Create `backend/tests/test_schema.py`:

```python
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
```

- [ ] **Step 3: Run them to verify they fail**

Run: `cd backend && pytest tests/test_schema.py -v`
Expected: FAIL with `relation "sources" does not exist`.

- [ ] **Step 4: Write the migration**

Create `db/migrations/20261016000001_create_schema.sql`:

```sql
-- migrate:up
create table sources (
  id int generated always as identity primary key, provider text not null unique, name text not null, license text
);

create table assets (
  id int generated always as identity primary key, ticker text not null unique, name text not null,
  asset_type text not null check (asset_type in
    ('STOCK', 'ETF', 'INDEX', 'BOND', 'FX', 'COMMODITY', 'CRYPTO', 'RATE', 'ECONOMIC_INDICATOR')),
  country text, currency text
);

create table metrics (
  id int generated always as identity primary key, code text not null unique, name text not null,
  category text not null, unit text not null, kind text not null check (kind in ('raw', 'derived')),
  nature text not null check (nature in ('stock', 'flow')),
  aggregation_method text not null
    check (aggregation_method in ('LAST', 'END_OF_PERIOD', 'AVERAGE', 'SUM', 'COMPOUND'))
);

create table prices (
  asset_id int not null references assets (id), trade_date date not null,
  source_id int not null references sources (id), close numeric not null, volume numeric,
  primary key (asset_id, trade_date)
);

create table observations (
  id bigint generated always as identity primary key,
  asset_id int not null references assets (id), metric_id int not null references metrics (id),
  source_id int not null references sources (id), period_start date, period_end date not null,
  check (period_start is null or period_start <= period_end),
  unique nulls not distinct (asset_id, metric_id, source_id, period_start, period_end)
);
create index observations_lookup on observations (asset_id, metric_id, period_end);

create table observation_vintages (
  id bigint generated always as identity primary key,
  observation_id bigint not null references observations (id), value numeric not null,
  published_at timestamptz not null,
  published_at_source text not null check (published_at_source in ('source', 'collected')),
  revision_number smallint not null, unique (observation_id, published_at), unique (observation_id, revision_number)
);

create table ingestion_runs (
  id bigint generated always as identity primary key, source_id int not null references sources (id),
  scope text not null, status text not null check (status in ('running', 'succeeded', 'failed')), error text,
  started_at timestamptz not null default now(), finished_at timestamptz
);

create function forbid_vintage_update() returns trigger language plpgsql as $$
begin
  raise exception 'observation_vintages is append-only';
end $$;

create trigger observation_vintages_no_update before update on observation_vintages
  for each row execute function forbid_vintage_update();

-- migrate:down
drop trigger observation_vintages_no_update on observation_vintages;
drop function forbid_vintage_update();
drop table ingestion_runs;
drop table observation_vintages;
drop table observations;
drop table prices;
drop table metrics;
drop table assets;
drop table sources;
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_schema.py -v`
Expected: 6 passed.

- [ ] **Step 6: Check the real migration tool accepts the file**

Run (from the repo root, with `.env` copied from `.env.example`):

```bash
docker compose up -d db
dbmate up && dbmate rollback && dbmate up
```

Expected: `Applying: 20261016000001_create_schema.sql`, then `Rolling back`, then `Applying` again, no error. If `dbmate` is missing: `brew install dbmate`.

- [ ] **Step 7: Commit**

```bash
git add db backend/tests
git commit -m "feat: add core schema with append-only vintages"
```

---

### Task 3: `v_observations` view and reference data

**Files:**
- Create: `db/migrations/20261016000002_create_v_observations.sql`, `db/migrations/20261016000003_seed_reference_data.sql`
- Modify: `docs/superpowers/specs/2026-10-16-data-foundation-design.md` (view sketch)
- Test: `backend/tests/test_view.py`

**Interfaces:**
- Consumes: tables and the `ref` fixture from Task 2.
- Produces: view `v_observations(asset_id, metric_id, source_id, period_start, period_end, value, published_at, published_at_source, revision_number)`; seeded source `fred`, metrics `PRICE_CLOSE`, `VOLUME`, `FED_FUNDS`, `US10Y`, `CPI`, `UNEMPLOYMENT`, `GDP`, assets `US_FED_FUNDS`, `US10Y`, `US_CPI`, `US_UNEMPLOYMENT`, `US_GDP`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_view.py`:

```python
from datetime import date, datetime, timezone
from decimal import Decimal

UTC = timezone.utc
VIEW_SQL = (
    "select m.code, v.period_start, v.period_end, v.value, v.published_at, v.published_at_source, v.revision_number "
    "from v_observations v join metrics m on m.id = v.metric_id where v.asset_id = %s order by m.code, v.published_at"
)


def add_price(conn, ref, trade_date, close, volume):
    conn.execute(
        "insert into prices (asset_id, trade_date, source_id, close, volume) values (%s, %s, %s, %s, %s)",
        [ref.asset, trade_date, ref.source, close, volume],
    )


def test_reference_data_is_seeded(conn):
    metrics = {row[0] for row in conn.execute("select code from metrics")}
    tickers = {row[0] for row in conn.execute("select ticker from assets")}
    providers = {row[0] for row in conn.execute("select provider from sources")}
    assert {"PRICE_CLOSE", "VOLUME", "FED_FUNDS", "US10Y", "CPI", "UNEMPLOYMENT", "GDP"} <= metrics
    assert {"US_FED_FUNDS", "US10Y", "US_CPI", "US_UNEMPLOYMENT", "US_GDP"} <= tickers
    assert "fred" in providers


def test_a_price_appears_as_close_and_volume_rows(conn, ref):
    add_price(conn, ref, date(2024, 3, 15), Decimal("878.37"), Decimal("100"))
    rows = conn.execute(VIEW_SQL, [ref.asset]).fetchall()
    assert [row[0] for row in rows] == ["PRICE_CLOSE", "VOLUME"]
    code, period_start, period_end, value, published_at, source, revision = rows[0]
    assert (period_start, period_end, value) == (None, date(2024, 3, 15), Decimal("878.37"))
    assert (published_at, source, revision) == (datetime(2024, 3, 16, tzinfo=UTC), "source", 0)


def test_a_null_volume_produces_no_volume_row(conn, ref):
    add_price(conn, ref, date(2024, 3, 15), Decimal("878.37"), None)
    assert [row[0] for row in conn.execute(VIEW_SQL, [ref.asset])] == ["PRICE_CLOSE"]


def test_vintages_appear_with_their_own_published_at(conn, ref):
    observation_id = conn.execute(
        "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
        "values (%s, %s, %s, %s, %s) returning id",
        [ref.asset, ref.metric, ref.source, date(2024, 1, 1), date(2024, 3, 31)],
    ).fetchone()[0]
    for revision, (value, day) in enumerate([("100", 25), ("110", 30)]):
        conn.execute(
            "insert into observation_vintages (observation_id, value, published_at, published_at_source, "
            "revision_number) values (%s, %s, %s, 'source', %s)",
            [observation_id, Decimal(value), datetime(2024, 4, day, tzinfo=UTC), revision],
        )
    rows = conn.execute(VIEW_SQL, [ref.asset]).fetchall()
    assert [(row[3], row[4].day, row[6]) for row in rows] == [(Decimal("100"), 25, 0), (Decimal("110"), 30, 1)]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && pytest tests/test_view.py -v`
Expected: FAIL with `relation "v_observations" does not exist` (and the seed test failing on missing codes).

- [ ] **Step 3: Write the view migration**

Create `db/migrations/20261016000002_create_v_observations.sql`:

```sql
-- migrate:up
create view v_observations as
select o.asset_id, o.metric_id, o.source_id, o.period_start, o.period_end, v.value, v.published_at,
       v.published_at_source, v.revision_number
from observations o join observation_vintages v on v.observation_id = o.id
union all
select p.asset_id, m.id, p.source_id, null::date, p.trade_date, p.close,
       (p.trade_date + 1)::timestamp at time zone 'UTC', 'source', 0::smallint
from prices p join metrics m on m.code = 'PRICE_CLOSE'
union all
select p.asset_id, m.id, p.source_id, null::date, p.trade_date, p.volume,
       (p.trade_date + 1)::timestamp at time zone 'UTC', 'source', 0::smallint
from prices p join metrics m on m.code = 'VOLUME' where p.volume is not null;

-- migrate:down
drop view v_observations;
```

- [ ] **Step 4: Write the seed migration**

Create `db/migrations/20261016000003_seed_reference_data.sql`:

```sql
-- migrate:up
insert into sources (provider, name) values ('fred', 'FRED / ALFRED');

insert into metrics (code, name, category, unit, kind, nature, aggregation_method) values
  ('PRICE_CLOSE', 'Closing price', 'Performance', 'currency', 'raw', 'stock', 'LAST'),
  ('VOLUME', 'Trading volume', 'Performance', 'shares', 'raw', 'flow', 'SUM'),
  ('FED_FUNDS', 'Federal funds effective rate', 'Macro', 'percent', 'raw', 'flow', 'AVERAGE'),
  ('US10Y', 'US 10 year Treasury yield', 'Macro', 'percent', 'raw', 'stock', 'END_OF_PERIOD'),
  ('CPI', 'Consumer price index', 'Macro', 'index', 'raw', 'flow', 'END_OF_PERIOD'),
  ('UNEMPLOYMENT', 'Unemployment rate', 'Macro', 'percent', 'raw', 'flow', 'END_OF_PERIOD'),
  ('GDP', 'Real gross domestic product', 'Macro', 'billions_usd', 'raw', 'flow', 'END_OF_PERIOD');

insert into assets (ticker, name, asset_type, country, currency) values
  ('US_FED_FUNDS', 'US Federal Funds Effective Rate', 'RATE', 'USA', 'USD'),
  ('US10Y', 'US 10 Year Treasury Yield', 'RATE', 'USA', 'USD'),
  ('US_CPI', 'US Consumer Price Index', 'ECONOMIC_INDICATOR', 'USA', 'USD'),
  ('US_UNEMPLOYMENT', 'US Unemployment Rate', 'ECONOMIC_INDICATOR', 'USA', 'USD'),
  ('US_GDP', 'US Real GDP', 'ECONOMIC_INDICATOR', 'USA', 'USD');

-- migrate:down
delete from assets where ticker in ('US_FED_FUNDS', 'US10Y', 'US_CPI', 'US_UNEMPLOYMENT', 'US_GDP');
delete from metrics where code in ('PRICE_CLOSE', 'VOLUME', 'FED_FUNDS', 'US10Y', 'CPI', 'UNEMPLOYMENT', 'GDP');
delete from sources where provider = 'fred';
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_view.py tests/test_schema.py -v`
Expected: all passed.

- [ ] **Step 6: Align the spec with the stock convention**

In the spec, prices use `period_start` null (stock convention) rather than `trade_date`. In `docs/superpowers/specs/2026-10-16-data-foundation-design.md`, replace

```
select p.asset_id, m.id, p.source_id, p.trade_date, p.trade_date,
       p.close, (p.trade_date + 1)::timestamptz, 'source', 0
```

with

```
select p.asset_id, m.id, p.source_id, null::date, p.trade_date, p.close,
       (p.trade_date + 1)::timestamp at time zone 'UTC', 'source', 0::smallint
```

- [ ] **Step 7: Check dbmate and commit**

Run: `dbmate up && dbmate rollback && dbmate rollback && dbmate rollback && dbmate up`
Expected: all three migrations apply, roll back and re-apply without error.

```bash
git add db backend/tests docs
git commit -m "feat: add unified observations view and seed reference data"
```

---

### Task 4: Domain models and Provider protocol

**Files:**
- Create: `backend/src/meridian/domain/__init__.py`, `backend/src/meridian/domain/models.py`
- Create: `backend/src/meridian/providers/__init__.py`, `backend/src/meridian/providers/base.py`
- Test: `backend/tests/test_domain.py`

**Interfaces:**
- Produces (`meridian.domain.models`): frozen Pydantic models `Asset(id, ticker)`, `Metric(id, code)`, `Source(id, provider)`, `Observation(id, asset_id, metric_id, source_id, period_start, period_end)`, `Vintage(id, observation_id, value, published_at, published_at_source, revision_number)`, `NormalizedRecord(asset_ticker, metric_code, period_start, period_end, value, published_at=None)`, `FetchRequest(ticker, start=None, end=None)`, `AsOfQuery(ticker, metric_code, as_of, mode="strict")`, `AsOfValue(period_start, period_end, value, published_at, revision_number, date_approximate)`, `IngestionResult(run_id, inserted, skipped)`; type aliases `PublishedAtSource`, `AsOfMode`.
- Produces (`meridian.providers.base`): `Provider` protocol with `name: str`, `publishes_exact_dates: bool`, `fetch(self, request: FetchRequest) -> Iterable[NormalizedRecord]`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_domain.py`:

```python
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from meridian.domain.models import AsOfQuery, FetchRequest, NormalizedRecord

UTC = timezone.utc


def record(**overrides):
    fields = dict(asset_ticker="US_GDP", metric_code="GDP", period_start=date(2024, 1, 1),
                  period_end=date(2024, 3, 31), value="22000.123456789123", published_at=None)
    return NormalizedRecord(**{**fields, **overrides})


def test_value_keeps_every_digit_as_a_decimal():
    assert record().value == Decimal("22000.123456789123")


def test_naive_published_at_is_rejected():
    with pytest.raises(ValidationError):
        record(published_at=datetime(2024, 4, 25))


def test_aware_published_at_is_accepted():
    assert record(published_at=datetime(2024, 4, 25, tzinfo=UTC)).published_at.tzinfo is not None


def test_period_start_after_period_end_is_rejected():
    with pytest.raises(ValidationError):
        record(period_start=date(2024, 4, 1))


def test_stock_record_may_have_no_period_start():
    assert record(period_start=None).period_start is None


def test_records_are_immutable():
    with pytest.raises(ValidationError):
        record().value = Decimal("1")


def test_as_of_query_rejects_naive_datetime():
    with pytest.raises(ValidationError):
        AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(2024, 5, 1))


def test_as_of_query_defaults_to_strict_and_unknown_mode_is_rejected():
    query = AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(2024, 5, 1, tzinfo=UTC))
    assert query.mode == "strict"
    with pytest.raises(ValidationError):
        AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(2024, 5, 1, tzinfo=UTC), mode="lax")


def test_fetch_request_dates_are_optional():
    assert FetchRequest(ticker="US_GDP").start is None
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && pytest tests/test_domain.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'meridian.domain'`.

- [ ] **Step 3: Write the models**

Create the empty files `backend/src/meridian/domain/__init__.py` and `backend/src/meridian/providers/__init__.py`.

Create `backend/src/meridian/domain/models.py`:

```python
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator

PublishedAtSource = Literal["source", "collected"]
AsOfMode = Literal["strict", "soft"]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Asset(Frozen):
    id: int
    ticker: str


class Metric(Frozen):
    id: int
    code: str


class Source(Frozen):
    id: int
    provider: str


class Observation(Frozen):
    id: int
    asset_id: int
    metric_id: int
    source_id: int
    period_start: date | None
    period_end: date


class Vintage(Frozen):
    id: int
    observation_id: int
    value: Decimal
    published_at: AwareDatetime
    published_at_source: PublishedAtSource
    revision_number: int


class NormalizedRecord(Frozen):
    asset_ticker: str
    metric_code: str
    period_start: date | None
    period_end: date
    value: Decimal
    published_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def period_must_be_ordered(self):
        if self.period_start is not None and self.period_start > self.period_end:
            raise ValueError("period_start must not be after period_end")
        return self


class FetchRequest(Frozen):
    ticker: str
    start: date | None = None
    end: date | None = None


class AsOfQuery(Frozen):
    ticker: str
    metric_code: str
    as_of: AwareDatetime
    mode: AsOfMode = "strict"


class AsOfValue(Frozen):
    period_start: date | None
    period_end: date
    value: Decimal
    published_at: AwareDatetime
    revision_number: int
    date_approximate: bool


class IngestionResult(Frozen):
    run_id: int
    inserted: int
    skipped: int
```

Create `backend/src/meridian/providers/base.py`:

```python
from collections.abc import Iterable
from typing import Protocol

from meridian.domain.models import FetchRequest, NormalizedRecord


class Provider(Protocol):
    name: str
    publishes_exact_dates: bool

    def fetch(self, request: FetchRequest) -> Iterable[NormalizedRecord]: ...
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_domain.py -v && ruff check .`
Expected: 9 passed, lint clean.

- [ ] **Step 5: Commit**

```bash
git add backend
git commit -m "feat: add domain models and provider protocol"
```

---

### Task 5: Repositories (catalog, observations, runs)

**Files:**
- Create: `backend/src/meridian/sql_loader.py`, `backend/src/meridian/sql/__init__.py`
- Create: `backend/src/meridian/sql/asset_by_ticker.sql`, `metric_by_code.sql`, `source_by_provider.sql`, `observation_get_or_create.sql`, `vintage_latest.sql`, `vintage_exists.sql`, `vintage_add.sql`, `run_start.sql`, `run_finish.sql`
- Create: `backend/src/meridian/repositories/__init__.py`, `backend/src/meridian/repositories/ports.py`, `backend/src/meridian/repositories/postgres.py`
- Modify: `docs/superpowers/specs/2026-10-16-data-foundation-design.md` (add `SourceRepository`)
- Test: `backend/tests/test_repositories.py`

**Interfaces:**
- Consumes: domain models from Task 4, schema from Task 2.
- Produces (`meridian.repositories.postgres`, each built with `Class(conn: psycopg.Connection)`):
  - `PostgresAssetRepository.get_by_ticker(ticker: str) -> Asset | None`
  - `PostgresMetricRepository.get_by_code(code: str) -> Metric | None`
  - `PostgresSourceRepository.get_by_provider(provider: str) -> Source | None`
  - `PostgresObservationRepository`: `transaction() -> ContextManager`, `get_or_create(asset_id: int, metric_id: int, source_id: int, period_start: date | None, period_end: date) -> Observation`, `latest_vintage(observation_id: int) -> Vintage | None`, `vintage_exists(observation_id: int, published_at: datetime) -> bool`, `add_vintage(observation_id: int, value: Decimal, published_at: datetime, published_at_source: PublishedAtSource) -> Vintage`, `as_of(query: AsOfQuery) -> list[AsOfValue]` (added in Task 6)
  - `PostgresIngestionRunRepository`: `start(source_id: int, scope: str) -> int`, `finish(run_id: int, status: str, error: str | None = None) -> None`
- Produces (`meridian.repositories.ports`): matching `Protocol` classes `AssetRepository`, `MetricRepository`, `SourceRepository`, `ObservationRepository`, `IngestionRunRepository`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_repositories.py`:

```python
from datetime import date, datetime, timezone
from decimal import Decimal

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
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && pytest tests/test_repositories.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'meridian.repositories'`.

- [ ] **Step 3: Write the SQL loader and query files**

Create the empty file `backend/src/meridian/sql/__init__.py`, then `backend/src/meridian/sql_loader.py`:

```python
from functools import cache
from importlib.resources import files


@cache
def load_sql(name: str) -> str:
    return files("meridian.sql").joinpath(f"{name}.sql").read_text()
```

Create these files under `backend/src/meridian/sql/`:

`asset_by_ticker.sql`:
```sql
select id, ticker from assets where ticker = %(ticker)s;
```

`metric_by_code.sql`:
```sql
select id, code from metrics where code = %(code)s;
```

`source_by_provider.sql`:
```sql
select id, provider from sources where provider = %(provider)s;
```

`observation_get_or_create.sql`:
```sql
with inserted as (
  insert into observations (asset_id, metric_id, source_id, period_start, period_end)
  values (%(asset_id)s, %(metric_id)s, %(source_id)s, %(period_start)s::date, %(period_end)s)
  on conflict do nothing
  returning id, asset_id, metric_id, source_id, period_start, period_end
)
select * from inserted
union all
select id, asset_id, metric_id, source_id, period_start, period_end from observations
where asset_id = %(asset_id)s and metric_id = %(metric_id)s and source_id = %(source_id)s
  and period_start is not distinct from %(period_start)s::date and period_end = %(period_end)s
limit 1;
```

`vintage_latest.sql`:
```sql
select id, observation_id, value, published_at, published_at_source, revision_number
from observation_vintages where observation_id = %(observation_id)s
order by published_at desc, revision_number desc limit 1;
```

`vintage_exists.sql`:
```sql
select exists (
  select 1 from observation_vintages
  where observation_id = %(observation_id)s and published_at = %(published_at)s
) as present;
```

`vintage_add.sql`:
```sql
insert into observation_vintages (observation_id, value, published_at, published_at_source, revision_number)
select %(observation_id)s, %(value)s, %(published_at)s, %(published_at_source)s, coalesce(max(revision_number) + 1, 0)
from observation_vintages where observation_id = %(observation_id)s
returning id, observation_id, value, published_at, published_at_source, revision_number;
```

`run_start.sql`:
```sql
insert into ingestion_runs (source_id, scope, status) values (%(source_id)s, %(scope)s, 'running') returning id;
```

`run_finish.sql`:
```sql
update ingestion_runs set status = %(status)s, error = %(error)s, finished_at = now() where id = %(run_id)s;
```

- [ ] **Step 4: Write the ports**

Create the empty file `backend/src/meridian/repositories/__init__.py`, then `backend/src/meridian/repositories/ports.py`:

```python
from contextlib import AbstractContextManager
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

from meridian.domain.models import (
    Asset, AsOfQuery, AsOfValue, Metric, Observation, PublishedAtSource, Source, Vintage,
)


class AssetRepository(Protocol):
    def get_by_ticker(self, ticker: str) -> Asset | None: ...


class MetricRepository(Protocol):
    def get_by_code(self, code: str) -> Metric | None: ...


class SourceRepository(Protocol):
    def get_by_provider(self, provider: str) -> Source | None: ...


class ObservationRepository(Protocol):
    def transaction(self) -> AbstractContextManager[object]: ...

    def get_or_create(
        self, asset_id: int, metric_id: int, source_id: int, period_start: date | None, period_end: date
    ) -> Observation: ...

    def latest_vintage(self, observation_id: int) -> Vintage | None: ...

    def vintage_exists(self, observation_id: int, published_at: datetime) -> bool: ...

    def add_vintage(
        self, observation_id: int, value: Decimal, published_at: datetime, published_at_source: PublishedAtSource
    ) -> Vintage: ...

    def as_of(self, query: AsOfQuery) -> list[AsOfValue]: ...


class IngestionRunRepository(Protocol):
    def start(self, source_id: int, scope: str) -> int: ...

    def finish(self, run_id: int, status: str, error: str | None = None) -> None: ...
```

- [ ] **Step 5: Write the psycopg implementations**

Create `backend/src/meridian/repositories/postgres.py`:

```python
from datetime import date, datetime
from decimal import Decimal

import psycopg
from psycopg.rows import dict_row

from meridian.domain.models import Asset, Metric, Observation, PublishedAtSource, Source, Vintage
from meridian.sql_loader import load_sql


def _rows(conn: psycopg.Connection, name: str, params: dict) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(load_sql(name), params)
        return cursor.fetchall()


def _one(conn: psycopg.Connection, name: str, params: dict) -> dict | None:
    rows = _rows(conn, name, params)
    return rows[0] if rows else None


class PostgresAssetRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def get_by_ticker(self, ticker: str) -> Asset | None:
        row = _one(self._conn, "asset_by_ticker", {"ticker": ticker})
        return Asset(**row) if row else None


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
        return Observation(**_one(self._conn, "observation_get_or_create", params))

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


class PostgresIngestionRunRepository:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def start(self, source_id: int, scope: str) -> int:
        return _one(self._conn, "run_start", {"source_id": source_id, "scope": scope})["id"]

    def finish(self, run_id: int, status: str, error: str | None = None) -> None:
        self._conn.execute(load_sql("run_finish"), {"run_id": run_id, "status": status, "error": error})
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_repositories.py -v && ruff check .`
Expected: 8 passed, lint clean.

- [ ] **Step 7: Update the spec and commit**

In the spec, in section 5, replace `` `MetricRepository`, `IngestionRunRepository` `` with `` `MetricRepository`, `SourceRepository`, `IngestionRunRepository` ``. The source repository is needed to resolve a provider name into a source id.

```bash
git add backend docs
git commit -m "feat: add postgres repositories with sql files"
```

---

### Task 6: As-of queries (strict and soft)

**Files:**
- Create: `backend/src/meridian/sql/as_of.sql`, `backend/tests/helpers.py`
- Modify: `backend/src/meridian/repositories/postgres.py` (add `as_of`)
- Test: `backend/tests/test_asof.py`

**Interfaces:**
- Consumes: `PostgresObservationRepository`, `AsOfQuery`, `AsOfValue`, view `v_observations`.
- Produces: `PostgresObservationRepository.as_of(query: AsOfQuery) -> list[AsOfValue]`, ordered by `period_end`; test helper `add_observation(conn, ref, period_start, period_end, vintages)` where `vintages` is a list of `(Decimal, datetime, "source" | "collected")`.

- [ ] **Step 1: Write the helper and the failing tests**

Create `backend/tests/helpers.py`:

```python
OBSERVATION_SQL = (
    "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
    "values (%s, %s, %s, %s, %s) returning id"
)
VINTAGE_SQL = (
    "insert into observation_vintages (observation_id, value, published_at, published_at_source, revision_number) "
    "values (%s, %s, %s, %s, %s)"
)


def add_observation(conn, ref, period_start, period_end, vintages):
    params = [ref.asset, ref.metric, ref.source, period_start, period_end]
    observation_id = conn.execute(OBSERVATION_SQL, params).fetchone()[0]
    for revision, (value, published_at, source) in enumerate(vintages):
        conn.execute(VINTAGE_SQL, [observation_id, value, published_at, source, revision])
    return observation_id
```

Create `backend/tests/test_asof.py`:

```python
from datetime import date, datetime, timezone
from decimal import Decimal

from helpers import add_observation
from meridian.domain.models import AsOfQuery
from meridian.repositories.postgres import PostgresObservationRepository

UTC = timezone.utc
Q1 = (date(2024, 1, 1), date(2024, 3, 31))
Q2 = (date(2024, 4, 1), date(2024, 6, 30))


def at(month, day, hour=0):
    return datetime(2024, month, day, hour, tzinfo=UTC)


def as_of(conn, when, mode="strict", metric_code="TEST_METRIC"):
    query = AsOfQuery(ticker="TST", metric_code=metric_code, as_of=when, mode=mode)
    return PostgresObservationRepository(conn).as_of(query)


def revised_quarter(conn, ref):
    vintages = [(Decimal("100"), at(4, 25), "source"), (Decimal("110"), at(5, 30), "source")]
    return add_observation(conn, ref, *Q1, vintages)


def test_strict_returns_nothing_before_the_first_publication(conn, ref):
    revised_quarter(conn, ref)
    assert as_of(conn, at(4, 24)) == []


def test_strict_returns_the_vintage_known_at_that_date(conn, ref):
    revised_quarter(conn, ref)
    first = as_of(conn, at(5, 1))
    assert [(v.value, v.revision_number, v.date_approximate) for v in first] == [(Decimal("100"), 0, False)]
    assert [v.value for v in as_of(conn, at(6, 15))] == [Decimal("110")]


def test_a_publication_exactly_at_the_requested_date_is_known(conn, ref):
    revised_quarter(conn, ref)
    assert [v.value for v in as_of(conn, at(5, 30))] == [Decimal("110")]


def test_strict_ignores_a_collected_date_that_is_after_the_request(conn, ref):
    revised_quarter(conn, ref)
    add_observation(conn, ref, *Q2, [(Decimal("7"), at(9, 1), "collected")])
    assert [v.period_end for v in as_of(conn, at(6, 30))] == [Q1[1]]


def test_soft_accepts_it_and_flags_the_date_as_approximate(conn, ref):
    revised_quarter(conn, ref)
    add_observation(conn, ref, *Q2, [(Decimal("7"), at(9, 1), "collected")])
    values = as_of(conn, at(6, 30), mode="soft")
    assert [(v.period_end, v.date_approximate) for v in values] == [(Q1[1], False), (Q2[1], True)]


def test_prices_are_not_known_before_their_session_ends(conn, ref):
    for day in (12, 13, 14):
        conn.execute("insert into prices (asset_id, trade_date, source_id, close) values (%s, %s, %s, %s)",
                     [ref.asset, date(2024, 3, day), ref.source, Decimal(day)])
    values = as_of(conn, at(3, 14, 12), metric_code="PRICE_CLOSE")
    assert [v.period_end.day for v in values] == [12, 13]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && pytest tests/test_asof.py -v`
Expected: FAIL with `AttributeError: 'PostgresObservationRepository' object has no attribute 'as_of'`.

- [ ] **Step 3: Write the query**

Create `backend/src/meridian/sql/as_of.sql`:

```sql
select latest.period_start, latest.period_end, latest.value, latest.published_at, latest.revision_number,
       latest.published_at_source = 'collected' as date_approximate
from (
  select distinct on (v.asset_id, v.metric_id, v.source_id, v.period_start, v.period_end) v.*
  from v_observations v
  join assets a on a.id = v.asset_id
  join metrics m on m.id = v.metric_id
  where a.ticker = %(ticker)s and m.code = %(metric_code)s
    and (v.published_at <= %(as_of)s or (%(soft)s and v.published_at_source = 'collected'))
  order by v.asset_id, v.metric_id, v.source_id, v.period_start, v.period_end,
           v.published_at desc, v.revision_number desc
) latest
order by latest.period_end;
```

- [ ] **Step 4: Add `as_of` to the repository**

In `backend/src/meridian/repositories/postgres.py`, add `AsOfQuery` and `AsOfValue` to the `meridian.domain.models` import and add this method to `PostgresObservationRepository`:

```python
    def as_of(self, query: AsOfQuery) -> list[AsOfValue]:
        params = {"ticker": query.ticker, "metric_code": query.metric_code, "as_of": query.as_of,
                  "soft": query.mode == "soft"}
        return [AsOfValue(**row) for row in _rows(self._conn, "as_of", params)]
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_asof.py -v && ruff check .`
Expected: 6 passed, lint clean.

- [ ] **Step 6: Commit**

```bash
git add backend
git commit -m "feat: add strict and soft as-of queries"
```

---

### Task 7: Idempotent ingestion service

**Files:**
- Create: `backend/src/meridian/ingestion/__init__.py`, `backend/src/meridian/ingestion/service.py`
- Test: `backend/tests/test_ingestion.py`

**Interfaces:**
- Consumes: the five repository protocols from Task 5, `Provider` from Task 4, `FetchRequest`, `NormalizedRecord`, `IngestionResult`.
- Produces (`meridian.ingestion.service`): `UnknownReference(Exception)` and `IngestionService(assets: AssetRepository, metrics: MetricRepository, sources: SourceRepository, observations: ObservationRepository, runs: IngestionRunRepository, clock: Callable[[], datetime])` with `run(provider: Provider, request: FetchRequest) -> IngestionResult`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_ingestion.py`:

```python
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
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && pytest tests/test_ingestion.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'meridian.ingestion'`.

- [ ] **Step 3: Write the service**

Create the empty file `backend/src/meridian/ingestion/__init__.py`, then `backend/src/meridian/ingestion/service.py`:

```python
from collections.abc import Callable
from datetime import datetime

from meridian.domain.models import FetchRequest, IngestionResult, NormalizedRecord
from meridian.providers.base import Provider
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

    def run(self, provider: Provider, request: FetchRequest) -> IngestionResult:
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

    def _ingest(self, provider: Provider, request: FetchRequest, source_id: int) -> tuple[int, int]:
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_ingestion.py -v && ruff check .`
Expected: 10 passed, lint clean.

- [ ] **Step 5: Commit**

```bash
git add backend
git commit -m "feat: add idempotent ingestion service with run tracking"
```

---

### Task 8: FredProvider

**Files:**
- Create: `backend/src/meridian/providers/fred.py`, `backend/tests/fixtures/fred_gdpc1_synthetic.json`
- Test: `backend/tests/test_fred_provider.py`

**Interfaces:**
- Consumes: `FetchRequest`, `NormalizedRecord`, the `Provider` protocol.
- Produces (`meridian.providers.fred`): `FredSeries(fred_id, ticker, metric_code, frequency, nature)`, `SERIES: dict[str, FredSeries]` keyed by ticker, `FredProvider(api_key: str, client: httpx.Client | None = None, base_url: str = "https://api.stlouisfed.org/fred", page_size: int = 100000)` with `name = "fred"`, `publishes_exact_dates = True`, `fetch(request) -> Iterator[NormalizedRecord]`.

- [ ] **Step 1: Verify the FRED API contract before coding against it**

Read https://fred.stlouisfed.org/docs/api/fred/series_observations.html and confirm, then write the findings as a short note at the end of this step in the commit message of Step 7:
- the endpoint path `series/observations` and the parameter names `series_id`, `api_key`, `file_type`, `realtime_start`, `realtime_end`, `observation_start`, `observation_end`, `limit`, `offset`;
- that a request spanning `realtime_start=1776-07-04` to `realtime_end=9999-12-31` returns every vintage as separate rows with their own `realtime_start`/`realtime_end`;
- that a missing value is the string `"."` and that the response carries `count`;
- the series ids `FEDFUNDS`, `DGS10`, `CPIAUCSL`, `UNRATE`, `GDPC1` and their frequencies.

If anything differs, adjust the fixture, the parameters and the tests below before continuing, and say so.

- [ ] **Step 2: Create the synthetic fixture and write the failing tests**

Create `backend/tests/fixtures/fred_gdpc1_synthetic.json`. The values are invented, only the shape is FRED's; replace it with a real recording made with your key if you want:

```json
{
  "realtime_start": "1776-07-04", "realtime_end": "9999-12-31", "count": 5, "offset": 0, "limit": 100000,
  "observations": [
    {"realtime_start": "2024-04-25", "realtime_end": "2024-05-29", "date": "2024-01-01", "value": "22000.123456789"},
    {"realtime_start": "2024-05-30", "realtime_end": "2024-06-26", "date": "2024-01-01", "value": "22100.5"},
    {"realtime_start": "2024-06-27", "realtime_end": "9999-12-31", "date": "2024-01-01", "value": "22150.25"},
    {"realtime_start": "2024-07-25", "realtime_end": "2024-08-28", "date": "2024-04-01", "value": "22300.0"},
    {"realtime_start": "2024-08-29", "realtime_end": "9999-12-31", "date": "2024-04-01", "value": "."}
  ]
}
```

Create `backend/tests/test_fred_provider.py`:

```python
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from meridian.domain.models import FetchRequest
from meridian.providers.fred import FredProvider

UTC = timezone.utc
FIXTURE = Path(__file__).parent / "fixtures" / "fred_gdpc1_synthetic.json"
OBSERVATIONS = json.loads(FIXTURE.read_text())["observations"]


def provider_for(observations, seen=None, page_size=100000):
    def handler(request):
        if seen is not None:
            seen.append(request)
        offset = int(request.url.params["offset"])
        limit = int(request.url.params["limit"])
        page = observations[offset:offset + limit]
        return httpx.Response(200, json={"count": len(observations), "observations": page})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return FredProvider(api_key="secret", client=client, page_size=page_size)


def obs(day, value, realtime_start="2024-05-01"):
    return {"realtime_start": realtime_start, "realtime_end": "9999-12-31", "date": day, "value": value}


def test_gdp_vintages_become_quarterly_records_published_at_their_realtime_start():
    records = list(provider_for(OBSERVATIONS).fetch(FetchRequest(ticker="US_GDP")))
    first = records[0]
    assert (first.asset_ticker, first.metric_code) == ("US_GDP", "GDP")
    assert (first.period_start, first.period_end) == (date(2024, 1, 1), date(2024, 3, 31))
    assert first.published_at == datetime(2024, 4, 25, tzinfo=UTC)
    assert [r.value for r in records[:3]] == [Decimal("22000.123456789"), Decimal("22100.5"), Decimal("22150.25")]


def test_missing_values_are_skipped():
    records = list(provider_for(OBSERVATIONS).fetch(FetchRequest(ticker="US_GDP")))
    assert len(records) == 4
    assert all(r.value > 0 for r in records)


def test_a_stock_series_has_no_period_start():
    records = list(provider_for([obs("2024-03-15", "4.25")]).fetch(FetchRequest(ticker="US10Y")))
    assert (records[0].period_start, records[0].period_end) == (None, date(2024, 3, 15))


def test_monthly_period_ends_on_the_last_day_of_the_month():
    records = list(provider_for([obs("2024-02-01", "310.5")]).fetch(FetchRequest(ticker="US_CPI")))
    assert (records[0].period_start, records[0].period_end) == (date(2024, 2, 1), date(2024, 2, 29))


def test_request_carries_the_key_the_full_vintage_range_and_the_dates():
    seen = []
    list(provider_for(OBSERVATIONS, seen).fetch(FetchRequest(ticker="US_GDP", start=date(2020, 1, 1))))
    params = seen[0].url.params
    assert params["series_id"] == "GDPC1" and params["api_key"] == "secret" and params["file_type"] == "json"
    assert (params["realtime_start"], params["realtime_end"]) == ("1776-07-04", "9999-12-31")
    assert params["observation_start"] == "2020-01-01" and "observation_end" not in params


def test_every_page_is_fetched():
    seen = []
    records = list(provider_for(OBSERVATIONS, seen, page_size=2).fetch(FetchRequest(ticker="US_GDP")))
    assert len(seen) == 3 and len(records) == 4


def test_unknown_ticker_is_rejected():
    with pytest.raises(ValueError):
        list(provider_for([]).fetch(FetchRequest(ticker="NOPE")))


def test_http_errors_are_raised():
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(500)))
    with pytest.raises(httpx.HTTPStatusError):
        list(FredProvider(api_key="secret", client=client).fetch(FetchRequest(ticker="US_GDP")))
```

- [ ] **Step 3: Run them to verify they fail**

Run: `cd backend && pytest tests/test_fred_provider.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'meridian.providers.fred'`.

- [ ] **Step 4: Write the provider**

Create `backend/src/meridian/providers/fred.py`:

```python
import calendar
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Literal

import httpx

from meridian.domain.models import FetchRequest, NormalizedRecord

Frequency = Literal["daily", "monthly", "quarterly"]
Nature = Literal["stock", "flow"]
EARLIEST_REALTIME = "1776-07-04"
LATEST_REALTIME = "9999-12-31"


@dataclass(frozen=True)
class FredSeries:
    fred_id: str
    ticker: str
    metric_code: str
    frequency: Frequency
    nature: Nature


SERIES = {
    series.ticker: series
    for series in (
        FredSeries("FEDFUNDS", "US_FED_FUNDS", "FED_FUNDS", "monthly", "flow"),
        FredSeries("DGS10", "US10Y", "US10Y", "daily", "stock"),
        FredSeries("CPIAUCSL", "US_CPI", "CPI", "monthly", "flow"),
        FredSeries("UNRATE", "US_UNEMPLOYMENT", "UNEMPLOYMENT", "monthly", "flow"),
        FredSeries("GDPC1", "US_GDP", "GDP", "quarterly", "flow"),
    )
}


def _end_of_period(frequency: Frequency, start: date) -> date:
    months = {"monthly": 1, "quarterly": 3}[frequency]
    last_month = start.month + months - 1
    return date(start.year, last_month, calendar.monthrange(start.year, last_month)[1])


class FredProvider:
    name = "fred"
    publishes_exact_dates = True

    def __init__(
        self, api_key: str, client: httpx.Client | None = None, base_url: str = "https://api.stlouisfed.org/fred",
        page_size: int = 100000,
    ):
        self._api_key, self._base_url, self._page_size = api_key, base_url, page_size
        self._client = client or httpx.Client(timeout=30)

    def fetch(self, request: FetchRequest) -> Iterator[NormalizedRecord]:
        series = SERIES.get(request.ticker)
        if series is None:
            raise ValueError(f"no FRED series configured for {request.ticker!r}")
        offset = 0
        while True:
            payload = self._get(series, request, offset)
            observations = payload["observations"]
            for observation in observations:
                record = self._record(series, observation)
                if record is not None:
                    yield record
            offset += len(observations)
            if not observations or offset >= payload["count"]:
                return

    def _get(self, series: FredSeries, request: FetchRequest, offset: int) -> dict:
        params = {"series_id": series.fred_id, "api_key": self._api_key, "file_type": "json",
                  "realtime_start": EARLIEST_REALTIME, "realtime_end": LATEST_REALTIME,
                  "limit": self._page_size, "offset": offset}
        if request.start:
            params["observation_start"] = request.start.isoformat()
        if request.end:
            params["observation_end"] = request.end.isoformat()
        response = self._client.get(f"{self._base_url}/series/observations", params=params)
        response.raise_for_status()
        return response.json()

    def _record(self, series: FredSeries, observation: dict) -> NormalizedRecord | None:
        if observation["value"] == ".":
            return None
        day = date.fromisoformat(observation["date"])
        stock = series.nature == "stock"
        published = date.fromisoformat(observation["realtime_start"])
        return NormalizedRecord(
            asset_ticker=series.ticker, metric_code=series.metric_code,
            period_start=None if stock else day, period_end=day if stock else _end_of_period(series.frequency, day),
            value=Decimal(observation["value"]), published_at=datetime.combine(published, time.min, tzinfo=UTC),
        )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `cd backend && pytest tests/test_fred_provider.py -v && ruff check .`
Expected: 8 passed, lint clean.

- [ ] **Step 6: Commit**

```bash
git add backend
git commit -m "feat: add FRED provider with vintage history"
```

---

### Task 9: Wiring, CLI and end-to-end proof

**Files:**
- Create: `backend/src/meridian/wiring.py`, `backend/src/meridian/ingest.py`
- Create: `backend/tests/test_end_to_end.py`, `backend/tests/test_ingest_cli.py`
- Modify: `docs/STATUS.md`, `docs/ROADMAP.md`

**Interfaces:**
- Consumes: everything from Tasks 4 to 8.
- Produces: `build_ingestion_service(conn: psycopg.Connection, clock: Callable[[], datetime] = ...) -> IngestionService`; `parse_args(argv: list[str] | None) -> argparse.Namespace` with `ticker`, `start`, `end`; `main(argv: list[str] | None = None) -> int`.

- [ ] **Step 1: Write the failing tests**

Create `backend/tests/test_end_to_end.py`:

```python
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
```

Create `backend/tests/test_ingest_cli.py`:

```python
from datetime import date

from meridian.ingest import parse_args


def test_parse_args_reads_ticker_and_optional_dates():
    args = parse_args(["US_GDP", "--start", "2020-01-01"])
    assert (args.ticker, args.start, args.end) == ("US_GDP", date(2020, 1, 1), None)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd backend && pytest tests/test_end_to_end.py tests/test_ingest_cli.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'meridian.wiring'`.

- [ ] **Step 3: Write the wiring and the CLI**

Create `backend/src/meridian/wiring.py`:

```python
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
```

Create `backend/src/meridian/ingest.py`:

```python
import argparse
import os
import sys
from datetime import date

import httpx
import psycopg

from meridian.domain.models import FetchRequest
from meridian.providers.fred import SERIES, FredProvider
from meridian.wiring import build_ingestion_service


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="meridian.ingest", description="Ingest a FRED series into Meridian")
    parser.add_argument("ticker", choices=sorted(SERIES))
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn, httpx.Client(timeout=30) as client:
        service = build_ingestion_service(conn)
        provider = FredProvider(os.environ["FRED_API_KEY"], client)
        try:
            result = service.run(provider, FetchRequest(ticker=args.ticker, start=args.start, end=args.end))
        except Exception as error:
            conn.commit()
            print(f"ingestion failed: {error}", file=sys.stderr)
            return 1
        conn.commit()
    print(f"run {result.run_id}: {result.inserted} inserted, {result.skipped} skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run the whole suite**

Run: `cd backend && pytest -v && ruff check .`
Expected: every test passes, lint clean.

- [ ] **Step 5: Prove the success criterion on real data (manual)**

Needs your FRED API key in `.env` and the compose database running with migrations applied (`docker compose up -d db && dbmate up`).

```bash
set -a && source .env && set +a
cd backend && python -m meridian.ingest US_GDP
python - <<'EOF'
import os
from datetime import datetime, timezone
import psycopg
from meridian.domain.models import AsOfQuery
from meridian.repositories.postgres import PostgresObservationRepository

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    repo = PostgresObservationRepository(conn)
    for year in (2015, 2020, 2025):
        query = AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(year, 12, 31, tzinfo=timezone.utc))
        print(year, [(v.period_end, v.value) for v in repo.as_of(query)][-1])
EOF
```

Expected: the last quarter known at each date, and for a quarter shown in two of the runs, different values at different as-of dates (GDP is revised). If every date returns the same value for a revised quarter, stop and investigate before going further. Also run the same ingestion a second time and check it reports `0 inserted`.

- [ ] **Step 6: Update the project docs**

In `docs/ROADMAP.md`, set the status of sub-project 1 to `Livré` once Step 5 passed. In `docs/STATUS.md`, replace the phase with "Sous-projet 1 livré, sous-projet 2 (moteur d'agrégation) à brainstormer", tick the remaining checklist items, and move the open questions that are still open (prix brut ou ajusté, performance d'ingestion, pré-ALFRED) into the next sub-project's inputs.

- [ ] **Step 7: Commit**

```bash
git add backend docs
git commit -m "feat: wire ingestion service and add FRED ingestion command"
```
