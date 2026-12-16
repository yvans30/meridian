# Aggregation Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `python -m meridian.matrix NFLX` affiche la matrice 8 indicateurs × périodes.

**Architecture:** une base commune en fonctions SQL (migration), un fichier SQL par ligne, un service Python qui les
assemble, une commande qui affiche.

**Tech Stack:** PostgreSQL 16, psycopg 3, Pydantic 2, pytest + testcontainers, dbmate.

**Spec:** `docs/superpowers/specs/2026-12-16-aggregation-engine-design.md`

## Global Constraints

- Travail sur `main`, sans branche ni worktree. Commits sans mention d'IA.
- Lignes de 120 colonnes remplies, commentaires rares. Code et commits en anglais.
- `today` est toujours un paramètre : jamais `current_date` en SQL.
- Produit des ratios exact (`numeric`), arrondi à 2 décimales à l'affichage seulement.
- Granularités : `day`, `week`, `month`, `quarter`, `year`.
- Tests depuis `backend/` : `.venv/bin/python -m pytest -q` et `.venv/bin/ruff check .`

## Review Focus

- `--periods` plus grand que l'historique : on affiche ce qui existe.
- `--periods 0` ou négatif : refusé par la ligne de commande.
- `--until` antérieur à la première séance : message clair, code 1.
- Ticker en minuscules (`nflx`) : accepté.
- Ticker d'une série macro, sans cours (`US_CPI`) : message clair, code 1.

---

### Task 1: Non seasonally adjusted CPI

**Files:**
- Create: `db/migrations/20261216000001_add_cpi_nsa_asset.sql`
- Modify: `backend/src/meridian/providers/fred.py` (`SERIES`)
- Test: `backend/tests/test_fred_provider.py`, `backend/tests/test_schema.py`

**Interfaces:**
- Produces: asset `US_CPI_NSA` (`ECONOMIC_INDICATOR`, `USA`, `USD`), series `CPIAUCNS` with metric `CPI`, monthly.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_unadjusted_price_index_is_a_monthly_series_of_its_own():
    record = next(iter(provider_for([obs("2025-11-01", "324.122")]).fetch(FetchRequest(ticker="US_CPI_NSA"))))
    assert (record.asset_ticker, record.metric_code, record.period_end) == ("US_CPI_NSA", "CPI", date(2025, 11, 30))


def test_the_unadjusted_price_index_asset_is_seeded(conn):
    assert conn.execute("select asset_type from assets where ticker = 'US_CPI_NSA'").fetchone() == (
        "ECONOMIC_INDICATOR",)
```

- [ ] **Step 2: Run, expect FAIL** (`no FRED series configured`, `None`)
- [ ] **Step 3: Add the series and the migration** (`-- migrate:up` insert, `-- migrate:down` delete)
- [ ] **Step 4: Run the whole suite, expect PASS**
- [ ] **Step 5: Commit** `feat: add the unadjusted consumer price index`

### Task 2: Shared SQL base

**Files:**
- Create: `db/migrations/20261216000002_create_matrix_base.sql`, `backend/tests/test_matrix_base.py`
- Modify: `backend/tests/helpers.py`

**Interfaces:**
- Produces (SQL):
  - aggregate `product(numeric)` (`sfunc = numeric_mul`, `initcond = '1'`)
  - `adjusted_prices(p_today date) returns table (asset_id int, trade_date date, close numeric, volume numeric)`
  - `latest_values() returns table (asset_id int, metric_id int, period_start date, period_end date, value numeric)`
  - `matrix_periods(p_asset_id int, p_granularity text, p_count int, p_until date, p_today date)
    returns table (period_start date, period_end date, partial boolean)`, ascending; `p_until` may be null
- Produces (helpers): `add_stock(conn, ticker, bars: dict[str, tuple[str, str]]) -> int` (date → close, volume; source
  `massive`), `add_split(conn, asset_id, ex_date, ratio)`,
  `add_values(conn, ticker, metric_code, period_start, period_end, values: list[str])` (one vintage per value, in order)

All three functions are `language sql stable`. `latest_values` uses `distinct on (asset_id, metric_id, o.id)` so that
filters on asset and metric reach the index. A quarter steps by `interval '3 months'`.

Partial rule: `period_end >= p_today`, or the period holds the asset's first session, or no session exists after
`period_end` and the last one is before the last weekday of the period.

- [ ] **Step 1: Write the failing tests**

```python
ZZA = {"2025-10-30": ("990", "100"), "2025-10-31": ("1000", "100"), "2025-11-14": ("1100", "200"),
       "2025-11-17": ("121", "3000"), "2025-11-28": ("120", "1000")}


@pytest.fixture
def zza(conn):
    asset_id = add_stock(conn, "ZZA", ZZA)
    add_split(conn, asset_id, "2025-11-17", 10)
    return asset_id


def closes(conn, asset_id, today):
    return conn.execute("select close, volume from adjusted_prices(%s) where asset_id = %s order by trade_date",
                        [today, asset_id]).fetchall()


def periods(conn, asset_id, granularity, count=12, until=None, today="2025-12-16"):
    return conn.execute("select period_start::text, period_end::text, partial from matrix_periods(%s, %s, %s, %s, %s)",
                        [asset_id, granularity, count, until, today]).fetchall()


def test_prices_before_an_executed_split_are_adjusted(conn, zza):
    assert closes(conn, zza, "2025-12-16") == [(99, 1000), (100, 1000), (110, 2000), (121, 3000), (120, 1000)]


def test_a_split_after_today_is_ignored(conn, zza):
    assert closes(conn, zza, "2025-11-14")[2] == (1100, 200)


def test_two_splits_multiply(conn, zza):
    add_split(conn, zza, "2025-11-28", 2)
    assert closes(conn, zza, "2025-12-16")[0] == (Decimal("49.5"), 2000)


def test_the_first_month_is_partial_and_a_finished_month_is_not(conn, zza):
    assert periods(conn, zza, "month") == [("2025-10-01", "2025-10-31", True), ("2025-11-01", "2025-11-30", False)]


def test_a_month_not_over_is_partial(conn, zza):
    assert periods(conn, zza, "month", today="2025-11-28")[-1][2] is True


def test_a_finished_month_without_its_last_sessions_is_partial(conn):
    asset_id = add_stock(conn, "ZZB", {"2025-10-31": ("10", "1"), "2025-11-20": ("11", "1")})
    assert periods(conn, asset_id, "month")[-1][2] is True


def test_a_week_and_a_quarter_span_their_calendar_bounds(conn):
    asset_id = add_stock(conn, "ZZC", {"2025-12-29": ("1", "1"), "2026-01-02": ("1", "1")})
    assert [p[:2] for p in periods(conn, asset_id, "week", today="2026-02-01")] == [("2025-12-29", "2026-01-04")]
    assert periods(conn, asset_id, "quarter", today="2026-02-01")[0][:2] == ("2025-10-01", "2025-12-31")


def test_count_and_until_choose_the_columns(conn, zza):
    assert [p[0] for p in periods(conn, zza, "day", count=2)] == ["2025-11-17", "2025-11-28"]
    assert [p[0] for p in periods(conn, zza, "month", count=1, until="2025-10-31")] == ["2025-10-01"]


def test_the_latest_vintage_wins(conn):
    add_values(conn, "US_CPI_NSA", "CPI", "2025-11-01", "2025-11-30", ["308", "309"])
    assert conn.execute("select value from latest_values() v join assets a on a.id = v.asset_id "
                        "where a.ticker = 'US_CPI_NSA'").fetchall() == [(309,)]
```

- [ ] **Step 2: Run, expect FAIL** (functions do not exist)
- [ ] **Step 3: Write the migration** (with `-- migrate:down` dropping functions and aggregate) and the helpers
- [ ] **Step 4: Run the whole suite, expect PASS**
- [ ] **Step 5: Commit** `feat: add the shared SQL base of the matrix`

### Task 3: Price rows

**Files:**
- Create: `backend/src/meridian/sql/matrix/{close,return,spread,volume}.sql`, `backend/tests/test_matrix_price_rows.py`

**Interfaces:**
- Consumes: Task 2 functions and helpers.
- Produces: every row file takes `%(asset_id)s, %(benchmark_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s`
  (a file may ignore `benchmark_id`) and returns `(period_start date, value numeric | null)`, one row per period of
  `matrix_periods`, ascending. Percentages and points are already multiplied by 100.

Return base: the last adjusted close strictly before `period_start`. Spread: the benchmark closes are taken at the
same two session dates as the asset; if one is missing the value is null.

- [ ] **Step 1: Write the failing tests** (reuse the `ZZA` data of Task 2)

```python
def row(conn, name, asset_id, benchmark_id=None, granularity="month", today="2025-12-16"):
    params = {"asset_id": asset_id, "benchmark_id": benchmark_id, "granularity": granularity, "count": 12,
              "until": None, "today": today}
    values = [value for _, value in conn.execute(load_sql(f"matrix/{name}"), params).fetchall()]
    return [None if value is None else round(value, 2) for value in values]


def test_close_is_the_last_adjusted_close(conn, zza):
    assert row(conn, "close", zza) == [100, 120]


def test_a_split_is_not_a_fall(conn, zza):
    assert row(conn, "return", zza) == [None, Decimal("20.00")]


def test_volume_is_summed_in_new_shares(conn, zza):
    assert row(conn, "volume", zza) == [2000, 6000]


def test_spread_is_in_points_between_the_same_sessions(conn, zza):
    spy = add_stock(conn, "SPY", {"2025-10-31": ("500", "1"), "2025-11-28": ("510", "1")})
    assert row(conn, "spread", zza, spy) == [None, Decimal("18.00")]


def test_spread_is_empty_when_the_benchmark_lacks_a_session(conn, zza):
    spy = add_stock(conn, "SPY", {"2025-10-31": ("500", "1"), "2025-11-26": ("510", "1")})
    assert row(conn, "spread", zza, spy) == [None, None]


def test_spread_is_empty_without_benchmark(conn, zza):
    assert row(conn, "spread", zza) == [None, None]
```

- [ ] **Step 2: Run, expect FAIL** (files missing)
- [ ] **Step 3: Write the four SQL files**
- [ ] **Step 4: Run, expect PASS**
- [ ] **Step 5: Commit** `feat: compute the price rows of the matrix`

### Task 4: Macro rows

**Files:**
- Create: `backend/src/meridian/sql/matrix/{fed_funds,us10y,inflation,unemployment}.sql`,
  `backend/tests/test_matrix_macro_rows.py`

**Interfaces:**
- Consumes: Task 2 base, the row contract of Task 3.

A value belongs to a period when its `period_end` falls inside it. `fed_funds`, `inflation` and `unemployment` are
null in `day` and `week`. Inflation reads `US_CPI_NSA`: latest month of the period against the value whose
`period_start` is one year earlier.

- [ ] **Step 1: Write the failing tests** (`row` helper as in Task 3; the asset only provides the periods)

```python
@pytest.fixture
def asset(conn):
    return add_stock(conn, "ZZM", {day: ("1", "1") for day in ["2025-09-30", "2025-10-31", "2025-11-28", "2025-12-15"]})


def test_fed_funds_is_the_average_of_the_months(conn, asset):
    for start, end, value in [("2025-07-01", "2025-07-31", "4.30"), ("2025-08-01", "2025-08-31", "4.20"),
                              ("2025-09-01", "2025-09-30", "4.00")]:
        add_values(conn, "US_FED_FUNDS", "FED_FUNDS", start, end, [value])
    assert row(conn, "fed_funds", asset, granularity="quarter") == [Decimal("4.17"), None]


def test_ten_year_is_the_last_daily_value(conn, asset):
    add_values(conn, "US10Y", "US10Y", None, "2025-11-14", ["4.10"])
    add_values(conn, "US10Y", "US10Y", None, "2025-11-28", ["4.02"])
    assert row(conn, "us10y", asset) == [None, None, Decimal("4.02"), None]


def test_inflation_compares_the_same_month_and_leaves_a_gap_empty(conn, asset):
    for start, end, value in [("2024-10-01", "2024-10-31", "299"), ("2024-11-01", "2024-11-30", "300"),
                              ("2024-12-01", "2024-12-31", "301"), ("2025-11-01", "2025-11-30", "309"),
                              ("2025-12-01", "2025-12-31", "307.02")]:
        add_values(conn, "US_CPI_NSA", "CPI", start, end, [value])
    assert row(conn, "inflation", asset) == [None, None, Decimal("3.00"), Decimal("2.00")]
    assert row(conn, "inflation", asset, granularity="quarter") == [None, Decimal("2.00")]


def test_unemployment_is_the_last_known_month(conn, asset):
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-10-01", "2025-10-31", ["4.4"])
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-11-01", "2025-11-30", ["4.6"])
    assert row(conn, "unemployment", asset, granularity="quarter") == [None, Decimal("4.60")]


@pytest.mark.parametrize("name", ["fed_funds", "inflation", "unemployment"])
@pytest.mark.parametrize("granularity", ["day", "week"])
def test_monthly_rows_are_empty_below_the_month(conn, asset, name, granularity):
    add_values(conn, "US_FED_FUNDS", "FED_FUNDS", "2025-11-01", "2025-11-30", ["4.00"])
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-11-01", "2025-11-30", ["4.6"])
    assert set(row(conn, name, asset, granularity=granularity)) == {None}
```

- [ ] **Step 2: Run, expect FAIL**
- [ ] **Step 3: Write the four SQL files**
- [ ] **Step 4: Run, expect PASS**
- [ ] **Step 5: Commit** `feat: compute the macro rows of the matrix`

### Task 5: Matrix service and command

**Files:**
- Create: `backend/src/meridian/timeline/{__init__,service}.py`, `backend/src/meridian/matrix.py`,
  `backend/tests/test_matrix_service.py`, `backend/tests/test_matrix_cli.py`
- Modify: `backend/src/meridian/domain/models.py`

**Interfaces:**
- Consumes: the eight row files.
- Produces:
  - models `MatrixPeriod(start: date, end: date, partial: bool)`, `MatrixRow(key: str, label: str,
    values: tuple[Decimal | None, ...])`, `Matrix(ticker: str, granularity: str, periods: tuple[MatrixPeriod, ...],
    rows: tuple[MatrixRow, ...], warnings: tuple[str, ...] = ())`
  - `build_matrix(conn, ticker: str, granularity: str, count: int, until: date | None, today: date) -> Matrix`,
    raises `NoPrices(message)` for an unknown ticker, a ticker without prices, or no session up to `until`
  - `meridian.matrix.render(matrix: Matrix) -> str`, `main(argv: list[str] | None = None) -> int`

Row order and labels: `Clôture ajustée`, `Rendement %`, `Écart au S&P 500 (points)`, `Volume ajusté (millions)`,
`Taux Fed %`, `Taux 10 ans %`, `Inflation sur un an %`, `Chômage %`.

Warnings: `SPY` not tracked (text contains `market add SPY`); a spread empty where the return is not (contains
`market refresh`); a macro series with no observation at all (contains `meridian.ingest <TICKER>`).

Display: title `<TICKER>, <granularity>`; headers `2025-11-28`, `2025-W48`, `2025-11`, `2025-Q4`, `2025`, followed by
`*` when partial; 2 decimals, volume divided by 1 000 000, `-` for null. Defaults `--granularity month --periods 12`.
The command needs only `DATABASE_URL`.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_matrix_has_the_eight_rows_in_order(conn, zza):
    matrix = build_matrix(conn, "zza", "month", 12, None, date(2025, 12, 16))
    assert [r.key for r in matrix.rows] == ["close", "return", "spread", "volume", "fed_funds", "us10y", "inflation",
                                            "unemployment"]
    assert (matrix.ticker, len(matrix.periods)) == ("ZZA", 2)


def test_missing_benchmark_and_series_are_reported(conn, zza):
    warnings = " ".join(build_matrix(conn, "ZZA", "month", 12, None, date(2025, 12, 16)).warnings)
    assert "market add SPY" in warnings and "meridian.ingest US_CPI_NSA" in warnings


def test_a_stale_benchmark_is_reported(conn, zza):
    add_stock(conn, "SPY", {"2025-10-31": ("500", "1")})
    assert any("market refresh" in w for w in build_matrix(conn, "ZZA", "month", 12, None, date(2025, 12, 16)).warnings)


@pytest.mark.parametrize("ticker, until", [("NOPE", None), ("US_CPI", None), ("ZZA", date(2025, 1, 1))])
def test_nothing_to_show_is_an_error(conn, zza, ticker, until):
    with pytest.raises(NoPrices):
        build_matrix(conn, ticker, "month", 12, until, date(2025, 12, 16))


def test_render_marks_partial_periods_and_missing_values():
    matrix = Matrix(
        ticker="ZZA", granularity="quarter",
        periods=(MatrixPeriod(start=date(2025, 10, 1), end=date(2025, 12, 31), partial=True),),
        rows=(MatrixRow(key="volume", label="Volume ajusté (millions)", values=(Decimal("12340000"),)),
              MatrixRow(key="close", label="Clôture ajustée", values=(None,))))
    text = render(matrix)
    assert "2025-Q4*" in text and "12.34" in text and text.splitlines()[-1].rstrip().endswith("-")


@pytest.mark.parametrize("periods", ["0", "-3"])
def test_periods_must_be_positive(periods):
    with pytest.raises(SystemExit):
        parse_args(["ZZA", "--periods", periods])
```

Also a `main` test in the style of `test_market_cli.py`: `psycopg.connect` and `build_matrix` monkeypatched, `NoPrices`
gives code 1 with the message on stderr, a missing `DATABASE_URL` gives code 2.

- [ ] **Step 2: Run, expect FAIL**
- [ ] **Step 3: Implement the models, the service (registry of rows as a tuple) and the command**
- [ ] **Step 4: Run the whole suite and ruff, expect PASS**
- [ ] **Step 5: Commit** `feat: show the timeline matrix of a stock`

### Task 6: Real data proof and documents

**Files:**
- Modify: `docs/DECISIONS.md` (D21, note on D4 and D9), `docs/ROADMAP.md`, `docs/STATUS.md`
- Create: `docs/diagrams/aggregation-engine.md` (Mermaid diagram of the spec)

- [ ] **Step 1:** apply the two migrations to the dev database (`dbmate up`, as the README describes)
- [ ] **Step 2:** `python -m meridian.ingest US_CPI_NSA`, then `python -m meridian.market refresh`
- [ ] **Step 3:** `python -m meridian.matrix NFLX --periods 3 --until 2025-11-30`; expect for 2025-11 the close
  `107.58`, the return `-3.85`, the spread `-4.04`, and `-` for the inflation of 2025-10
- [ ] **Step 4:** write the documents. `docs/STATUS.md` holds uncommitted notes of the user: keep them
- [ ] **Step 5: Commit** `docs: mark the aggregation engine as delivered`
