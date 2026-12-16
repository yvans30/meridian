# Timeline API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** trois appels HTTP en lecture : actions suivies, matrice, résumé d'une plage.

**Architecture:** FastAPI mince au-dessus de `meridian.timeline` ; le résumé suit D21 (requêtes SQL sur la base
commune).

**Tech Stack:** Python, FastAPI, uvicorn, psycopg 3, PostgreSQL 16, pytest + testcontainers.

**Spec:** `docs/superpowers/specs/2026-12-16-timeline-api-design.md`

## Global Constraints

- Travail sur `main`, sans branche ni worktree. Commits sans mention d'IA.
- Lignes de 120 colonnes remplies, commentaires rares. Code, messages d'API et commits en anglais, libellés en français.
- `today` est injecté, jamais `current_date`. Nombres JSON non arrondis. Écoute sur `127.0.0.1`.
- Erreurs : `{"detail": "..."}`, codes 404, 422, 503, sans adresse ni mot de passe de la base.
- Tests depuis `backend/` : `.venv/bin/python -m pytest -q` et `.venv/bin/ruff check .`

## Review Focus

- `from` et `to` égaux, un jour sans séance : 404 avec la plage demandée, pas une 500.
- Ticker en minuscules sur les trois appels : accepté.
- Base vide : `GET /assets` rend `[]`.
- Date mal formée (`until=novembre`) : 422 avec une phrase, pas la liste d'erreurs de FastAPI.
- Route inconnue : 404 au même format `{"detail": "..."}`.

---

### Task 1: Shared partial rule, row units, actionable message

**Files:**
- Create: `db/migrations/20261216000003_add_period_is_partial.sql`
- Modify: `backend/src/meridian/{domain/models.py, timeline/service.py, matrix.py}`,
  `backend/tests/{test_matrix_base,test_matrix_service,test_matrix_cli}.py`

**Interfaces:**
- Produces: SQL `period_is_partial(p_asset_id int, p_start date, p_end date, p_today date) returns boolean` (stable),
  used by `matrix_periods` ; `MatrixRow.unit: str` (`usd`, `percent`, `points`, `shares`) ; the volume label is
  `Volume ajusté`, and the command appends ` (millions)` ; `NoPrices` for a ticker without any price reads
  `no prices for X: run python -m meridian.market add X`.

`down` of the migration restores the previous body of `matrix_periods` and drops the function.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_range_is_partial_by_the_same_rule_as_a_column(conn, zza):
    def partial(start, end):
        return conn.execute("select period_is_partial(%s, %s, %s, %s)", [zza, start, end, "2025-12-16"]).fetchone()[0]

    assert partial("2025-11-01", "2025-11-30") is False
    assert partial("2025-10-01", "2025-11-30") is True  # holds the first session
    assert partial("2025-12-01", "2025-12-31") is True  # not over


def test_an_untracked_ticker_says_how_to_add_it(conn):
    with pytest.raises(NoPrices, match="run python -m meridian.market add NOPE"):
        build_matrix(conn, "nope", "month", 12, None, TODAY)


def test_each_row_has_its_unit(conn, zza):
    units = [row.unit for row in build_matrix(conn, "ZZA", "month", 12, None, TODAY).rows]
    assert units == ["usd", "percent", "points", "shares", "percent", "percent", "percent", "percent"]
```

In `test_matrix_cli.py`, the sample rows get a `unit`, the volume label loses `(millions)`, and the render test also
asserts `"Volume ajusté (millions)" in lines[2]`.

- [ ] **Step 2: Run, expect FAIL**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run the whole suite and ruff, expect PASS**
- [ ] **Step 5: Commit** `refactor: share the partial period rule and give rows a unit`

### Task 2: Range summary

**Files:**
- Create: `backend/src/meridian/timeline/summary.py`, `backend/src/meridian/sql/summary/{price,level,inflation}.sql`,
  `backend/tests/test_summary.py`
- Modify: `backend/src/meridian/domain/models.py`, `backend/src/meridian/timeline/service.py`

**Interfaces:**
- Consumes: `adjusted_prices`, `latest_values`, `period_is_partial`, `ROWS` and `NoPrices` of the matrix service.
- Produces:
  - models `MacroChange(key: str, label: str, unit: str, before: Decimal | None, after: Decimal | None)` and
    `Summary(ticker: str, start: date, end: date, partial: bool, price_return: Decimal | None,
    benchmark_return: Decimal | None, spread: Decimal | None, macro: tuple[MacroChange, ...],
    warnings: tuple[str, ...] = ())`
  - `build_summary(conn, ticker: str, start: date, end: date, today: date) -> Summary`; raises `NoPrices`, with
    `no prices for X between START and END` when the range holds no session

`level.sql` serves fed funds, 10 years and unemployment (parameters `series`, `metric`). `before`: latest value whose
`period_end < start`. `after`: latest value whose `period_end` is between `start` and `end`. Macro order: `fed_funds`,
`us10y`, `inflation`, `unemployment`, with the labels of `ROWS`.

Warnings: those of the monthly matrix. A monthly series is stale when it stops before the last month that ended on or
before `end`; no staleness warning while `end >= today`.

- [ ] **Step 1: Write the failing tests** (`zza` and `TODAY` as in `test_matrix_service.py`)

```python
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


def rounded(*values):
    return [None if value is None else round(value, 2) for value in values]


def test_returns_compare_the_end_of_the_range_with_the_close_before_it(conn, market):
    summary = build_summary(conn, "zza", date(2025, 11, 1), date(2025, 11, 30), TODAY)
    assert rounded(summary.price_return, summary.benchmark_return, summary.spread) == [20, 2, 18]
    assert (summary.ticker, summary.partial) == ("ZZA", False)


def test_macro_goes_from_before_the_range_to_its_end(conn, market):
    macro = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY).macro
    assert [(m.key, *rounded(m.before, m.after)) for m in macro] == [
        ("fed_funds", Decimal("4.09"), Decimal("3.88")), ("us10y", Decimal("4.10"), Decimal("4.02")),
        ("inflation", 2, 3), ("unemployment", Decimal("4.4"), None)]


def test_a_series_that_stops_early_is_reported(conn, market):
    warnings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY).warnings
    assert warnings == ("US_UNEMPLOYMENT stops at 2025-09-30: run python -m meridian.ingest US_UNEMPLOYMENT",)


def test_a_range_from_the_first_session_has_no_return(conn, market):
    summary = build_summary(conn, "ZZA", date(2025, 10, 1), date(2025, 11, 30), TODAY)
    assert (summary.price_return, summary.benchmark_return, summary.spread, summary.partial) == (None, None, None, True)


@pytest.mark.parametrize("ticker, start, end, message", [
    ("NOPE", date(2025, 11, 1), date(2025, 11, 30), "market add NOPE"),
    ("ZZA", date(2025, 11, 29), date(2025, 11, 29), "between 2025-11-29 and 2025-11-29")])
def test_a_range_without_sessions_is_an_error(conn, zza, ticker, start, end, message):
    with pytest.raises(NoPrices, match=message):
        build_summary(conn, ticker, start, end, TODAY)
```

- [ ] **Step 2: Run, expect FAIL**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run, expect PASS**
- [ ] **Step 5: Commit** `feat: summarise a range of the timeline`

### Task 3: HTTP API

**Files:**
- Create: `backend/src/meridian/api/{__init__,app,schemas,__main__}.py`,
  `backend/src/meridian/sql/tracked_assets.sql`, `backend/tests/test_api.py`, `docs/api/openapi.json`
- Modify: `backend/pyproject.toml` (`fastapi>=0.115`, `uvicorn>=0.30`)

**Interfaces:**
- Consumes: `build_matrix`, `build_summary`, `NoPrices`.
- Produces: `meridian.api.app.app`, dependencies `get_conn()` (one connection per request from `DATABASE_URL`) and
  `get_today() -> date`; `python -m meridian.api` serves on `127.0.0.1:8000`, `--openapi` prints the schema.
- Response shapes: exactly those of the spec. `return` and `from` are JSON names (`serialization_alias`), decimals are
  `float` in the response models.

Routes are plain `def`. `RequestValidationError` becomes a 422 whose `detail` is one sentence naming the parameter;
`start > end` is a 422; `NoPrices` a 404; `psycopg.OperationalError` a 503 `database unavailable`.

- [ ] **Step 1: Write the failing tests** (`zza` and `market` move to `conftest.py`)

```python
@pytest.fixture
def client(conn):
    app.dependency_overrides = {get_conn: lambda: conn, get_today: lambda: date(2025, 12, 16)}
    yield TestClient(app)
    app.dependency_overrides = {}


def test_assets_lists_what_has_prices(client, market):
    assert client.get("/assets").json() == [
        {"ticker": ticker, "name": ticker, "type": "STOCK", "currency": None, "first_session": first,
         "last_session": "2025-11-28"} for ticker, first in [("SPY", "2025-10-31"), ("ZZA", "2025-10-30")]]


def test_no_asset_is_an_empty_list(client):
    assert client.get("/assets").json() == []


def test_the_matrix_comes_by_rows_with_numbers(client, market):
    body = client.get("/assets/zza/matrix?periods=1&until=2025-11-30").json()
    assert body["asset"] == {"ticker": "ZZA", "name": "ZZA", "currency": None} and body["granularity"] == "month"
    assert body["periods"] == [{"start": "2025-11-01", "end": "2025-11-30", "partial": False}]
    assert [(r["key"], r["unit"], r["values"]) for r in body["rows"]] == [
        ("close", "usd", [120.0]), ("return", "percent", [20.0]), ("spread", "points", [18.0]),
        ("volume", "shares", [6000.0]), ("fed_funds", "percent", [3.88]), ("us10y", "percent", [4.02]),
        ("inflation", "percent", [3.0]), ("unemployment", "percent", [None])]
    assert body["rows"][0]["label"] == "Clôture ajustée"


def test_the_summary_of_a_range(client, market):
    body = client.get("/assets/ZZA/summary?from=2025-11-01&to=2025-11-30").json()
    assert (body["from"], body["to"], body["partial"]) == ("2025-11-01", "2025-11-30", False)
    assert (body["return"], body["benchmark_return"], body["spread"]) == (20.0, 2.0, 18.0)
    assert body["macro"][1] == {"key": "us10y", "label": "Taux 10 ans %", "unit": "percent", "before": 4.1,
                                "after": 4.02}


@pytest.mark.parametrize("url, status, text", [
    ("/assets/NOPE/matrix", 404, "market add NOPE"),
    ("/assets/ZZA/matrix?until=2020-01-01", 404, "2020-01-01"),
    ("/assets/ZZA/matrix?periods=0", 422, "periods"),
    ("/assets/ZZA/matrix?granularity=decade", 422, "granularity"),
    ("/assets/ZZA/matrix?until=novembre", 422, "until"),
    ("/assets/ZZA/summary?from=2025-11-30&to=2025-11-01", 422, "from"),
    ("/assets/ZZA/summary?to=2025-11-01", 422, "from"),
    ("/assets/ZZA/summary?from=2025-11-29&to=2025-11-29", 404, "2025-11-29"),
    ("/nothing", 404, "Not Found")])
def test_errors_are_a_sentence(client, zza, url, status, text):
    response = client.get(url)
    assert response.status_code == status and text in response.json()["detail"]


def test_an_unreachable_database_is_a_503_without_its_address(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:hunter2@127.0.0.1:1/x?connect_timeout=1")
    response = TestClient(app).get("/assets")
    assert (response.status_code, response.json()) == (503, {"detail": "database unavailable"})


def test_the_contract_is_the_committed_one():
    committed = Path(__file__).resolve().parents[2] / "docs" / "api" / "openapi.json"
    assert app.openapi() == json.loads(committed.read_text())
```

- [ ] **Step 2: Install the dependencies (`pip install -e ".[dev]"`), run, expect FAIL**
- [ ] **Step 3: Implement, then generate `docs/api/openapi.json` with `--openapi`**
- [ ] **Step 4: Run the whole suite and ruff, expect PASS**
- [ ] **Step 5: Commit** `feat: serve the timeline over HTTP`

### Task 4: Real data proof and documents

**Files:**
- Create: `docs/diagrams/timeline-api.md`
- Modify: `README.md`, `docs/{DECISIONS,ROADMAP,STATUS}.md`

- [ ] **Step 1:** `dbmate up`, start `python -m meridian.api`
- [ ] **Step 2:** `curl '127.0.0.1:8000/assets/NFLX/matrix?periods=3&until=2025-11-30'`, expect 107.58, -3.85, -4.04 ;
  `curl '127.0.0.1:8000/assets/NFLX/summary?from=2026-04-01&to=2026-09-30'`, expect a return of -27.63 and a 10 year
  rate from 4.30 to 5.29 ; then stop the server
- [ ] **Step 3:** write `D23`, the diagram, the README section ; `docs/STATUS.md` holds uncommitted notes of the user:
  keep them
- [ ] **Step 4: Commit** `docs: mark the timeline API as delivered`
