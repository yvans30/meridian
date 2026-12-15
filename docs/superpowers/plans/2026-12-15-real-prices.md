# Real Prices Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** charger de vrais cours quotidiens bruts et de vrais splits depuis Massive, avec un audit des corrections.

**Architecture:** trois protocoles de source implémentés par `MassiveProvider`, qui ne touche jamais la base. `PriceService` est le seul à écrire, via des repositories psycopg et des fichiers SQL. PostgreSQL archive par trigger toute correction.

**Tech Stack:** Python 3.12, PostgreSQL 16, psycopg 3, Pydantic 2, httpx, dbmate, pytest, testcontainers.

**Spec:** `docs/superpowers/specs/2026-12-15-real-prices-design.md` (D14 à D20).

## Global Constraints

- Pas d'ORM. SQL dans `db/migrations/` et `backend/src/meridian/sql/`. Les migrations existantes ne sont pas modifiées.
- Prix bruts uniquement (`adjusted=false`). Aucun ajustement de split dans ce plan (2b).
- Nombres lus en `Decimal`, jamais en `float`.
- `MASSIVE_API_KEY` vient de l'environnement, part dans `Authorization: Bearer`, jamais dans une URL, un message d'erreur ou un commit.
- Tests sans réseau, sur PostgreSQL jetable (Docker doit tourner). Lancés depuis `backend/` avec `.venv/bin/pytest`.
- Style : commentaires rares, lignes remplies jusqu'à 120 colonnes, pas de formateur automatique. `ruff check .` propre.
- Code et noms en anglais. Messages de commit courts, à l'impératif, **sans aucune mention d'IA ni trailer**.

## Review Focus

- `add nflx` en minuscules : même actif que `NFLX`, aucun doublon (tâche 5).
- `add US_GDP`, actif macro existant : refusé, aucun appel au fournisseur (tâche 5).
- `next_url` vers un autre hôte : erreur, la clé n'y est pas envoyée (tâche 4).
- Réponse de cours vide sur un actif existant : rien n'est effacé, un avertissement s'affiche (tâche 5).
- Barre sans volume : `volume` nul, pas d'erreur (tâche 4).

## Fichiers

```
db/migrations/20261215000001_add_corporate_actions_and_price_audit.sql
backend/src/meridian/
  domain/models.py          PriceRecord, CorporateAction, AssetInfo, SyncResult
  providers/base.py         ObservationProvider, PriceProvider, CorporateActionProvider, AssetDirectory
  providers/massive.py      MassiveProvider
  repositories/             prices, splits, création d'actif
  sql/*.sql                 une requête par fichier
  prices/service.py         PriceService
  wiring.py  market.py      assemblage et commandes add / refresh
backend/tests/test_price_audit.py test_price_repositories.py test_massive_provider.py test_price_service.py test_market_cli.py
```

---

### Task 1: Migration et audit

**Files:**
- Create: `db/migrations/20261215000001_add_corporate_actions_and_price_audit.sql`, `backend/tests/test_price_audit.py`
- Modify: `docs/diagrams/data-model.md`

**Interfaces:**
- Produces: tables `corporate_actions(asset_id, ex_date, action_type, source_id, ratio, amount)` (clé `asset_id, ex_date, action_type`), `price_revisions` et `corporate_action_revisions` (colonnes du §5 de la spec) ; source `massive`.

- [ ] **Step 1: Write the failing tests**

```python
def add_price(conn, ref, close="100", volume="10"):
    conn.execute("insert into prices (asset_id, trade_date, source_id, close, volume) values (%s, '2025-03-03', %s, %s, %s)",
                 [ref.asset, ref.source, close, volume])

def add_split(conn, ref, ratio="10", action_type="split"):
    conn.execute("insert into corporate_actions (asset_id, ex_date, action_type, source_id, ratio) "
                 "values (%s, '2025-11-17', %s, %s, %s)", [ref.asset, action_type, ref.source, ratio])

def price_revisions(conn):
    return conn.execute("select operation, old_close, new_close from price_revisions order by id").fetchall()

def test_update_and_delete_of_a_price_are_audited(conn, ref):
    add_price(conn, ref)
    conn.execute("update prices set close = 101")
    conn.execute("delete from prices")
    assert price_revisions(conn) == [("update", Decimal("100"), Decimal("101")), ("delete", Decimal("101"), None)]

def test_update_without_change_is_not_audited(conn, ref):
    add_price(conn, ref)
    conn.execute("update prices set close = 100.0, volume = 10")
    assert price_revisions(conn) == []

def test_split_change_and_removal_are_audited(conn, ref):
    add_split(conn, ref)
    conn.execute("update corporate_actions set ratio = 7")
    conn.execute("delete from corporate_actions")
    rows = conn.execute("select operation, old_ratio, new_ratio from corporate_action_revisions order by id").fetchall()
    assert rows == [("update", Decimal("10"), Decimal("7")), ("delete", Decimal("7"), None)]

@pytest.mark.parametrize("ratio, action_type", [("0", "split"), (None, "split"), ("10", "dividend")])
def test_invalid_actions_are_rejected(conn, ref, ratio, action_type):
    with pytest.raises(psycopg.errors.CheckViolation):
        add_split(conn, ref, ratio, action_type)

def test_massive_source_is_seeded(conn):
    assert conn.execute("select count(*) from sources where provider = 'massive'").fetchone()[0] == 1
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_price_audit.py -v` — Expected: FAIL, `relation "corporate_actions" does not exist`.
- [ ] **Step 3: Write the migration**, avec `-- migrate:up` et `-- migrate:down`. Une fonction trigger par table, déclenchée `after update or delete`, qui n'écrit sur `update` que si `(old.close, old.volume) is distinct from (new.close, new.volume)` (pour les splits : `ratio`). Contrainte : `action_type = 'split'` et `ratio is not null and ratio > 0`. `source_id` référence `sources`.
- [ ] **Step 4: Run** `.venv/bin/pytest -q` — Expected: tout passe.
- [ ] **Step 5: Mettre à jour le diagramme** (les trois tables et le flux `MassiveProvider` du §4 de la spec).
- [ ] **Step 6: Commit** `feat: add corporate actions and price audit tables`

---

### Task 2: Types et protocoles

**Files:**
- Modify: `backend/src/meridian/domain/models.py`, `providers/base.py`, `ingestion/service.py`
- Test: `backend/tests/test_domain.py` (ajouts)

**Interfaces:**
- Produces:
  - `PriceRecord(trade_date: date, close: Decimal, volume: Decimal | None = None)` : `close > 0`, `volume >= 0`, finis.
  - `CorporateAction(ex_date: date, action_type: Literal["split"], ratio: Decimal)` : `ratio > 0`, fini.
  - `AssetInfo(ticker: str, name: str, asset_type: Literal["STOCK", "ETF"], country: str, currency: str)`
  - `SyncResult(ticker: str, run_id: int, prices_inserted: int, prices_updated: int, actions_inserted: int, actions_updated: int, actions_deleted: int, warnings: tuple[str, ...] = ())`
  - `ObservationProvider` (l'actuel `Provider`, renommé) ; `PriceProvider.fetch_prices(request: FetchRequest) -> Iterable[PriceRecord]` ; `CorporateActionProvider.fetch_actions(ticker: str) -> Iterable[CorporateAction]` ; `AssetDirectory.lookup(ticker: str) -> AssetInfo | None`. Les trois nouveaux exposent `name: str`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("close", ["0", "-1", "NaN", "Infinity"])
def test_price_record_rejects_impossible_close(close):
    with pytest.raises(ValidationError):
        PriceRecord(trade_date=date(2025, 3, 3), close=Decimal(close))

def test_price_record_volume_is_optional():
    assert PriceRecord(trade_date=date(2025, 3, 3), close=Decimal("1")).volume is None

def test_split_ratio_must_be_positive():
    with pytest.raises(ValidationError):
        CorporateAction(ex_date=date(2025, 11, 17), action_type="split", ratio=Decimal("0"))
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_domain.py -v` — Expected: FAIL, `ImportError`.
- [ ] **Step 3: Implement** les types et protocoles, renommer `Provider` partout.
- [ ] **Step 4: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .` — Expected: tout passe.
- [ ] **Step 5: Commit** `feat: add price types and provider protocols`

---

### Task 3: Repositories

**Files:**
- Modify: `repositories/postgres.py`, `repositories/ports.py`, `domain/models.py` (`Asset`), `sql/asset_by_ticker.sql`, `sql/run_finish.sql`
- Create: `sql/asset_create.sql`, `asset_tracked.sql`, `price_upsert.sql`, `action_upsert.sql`, `action_delete_missing.sql`
- Test: `backend/tests/test_price_repositories.py`

**Interfaces:**
- Consumes: tables de la tâche 1, types de la tâche 2.
- Produces:
  - `Asset(id: int, ticker: str, asset_type: str)`
  - `PostgresAssetRepository.create(info: AssetInfo) -> Asset`, `.list_tracked() -> list[Asset]` (types `STOCK` et `ETF`, triés par ticker)
  - `Outcome = Literal["inserted", "updated", "unchanged"]`
  - `PostgresPriceRepository.upsert(asset_id: int, source_id: int, record: PriceRecord) -> Outcome`
  - `PostgresCorporateActionRepository.upsert(asset_id: int, source_id: int, action: CorporateAction) -> Outcome`, `.delete_missing(asset_id: int, source_id: int, keep: list[date]) -> int`, `.count(asset_id: int, source_id: int) -> int` (ajouter `action_count.sql`)

- [ ] **Step 1: Write the failing tests**

```python
def record(close, day=date(2025, 3, 3)):
    return PriceRecord(trade_date=day, close=Decimal(close), volume=Decimal("10"))

def split(day, ratio="10"):
    return CorporateAction(ex_date=day, action_type="split", ratio=Decimal(ratio))

def test_price_upsert_reports_what_happened(conn, ref):
    prices = PostgresPriceRepository(conn)
    outcomes = [prices.upsert(ref.asset, ref.source, record(c)) for c in ("100", "100.00", "101")]
    assert outcomes == ["inserted", "unchanged", "updated"]
    assert conn.execute("select count(*) from price_revisions").fetchone()[0] == 1

def test_delete_missing_only_removes_splits_absent_from_the_list(conn, ref):
    actions = PostgresCorporateActionRepository(conn)
    for day in (date(2015, 7, 15), date(2025, 11, 17)):
        actions.upsert(ref.asset, ref.source, split(day))
    assert actions.delete_missing(ref.asset, ref.source, [date(2025, 11, 17)]) == 1
    assert actions.count(ref.asset, ref.source) == 1

def test_created_stock_is_tracked_and_macro_asset_is_not(conn, ref):
    assets = PostgresAssetRepository(conn)
    info = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD")
    assert assets.create(info).asset_type == "STOCK"
    tickers = [a.ticker for a in assets.list_tracked()]
    assert "ZZT" in tickers and "TST" not in tickers

def test_run_duration_is_measured(conn, ref):
    runs = PostgresIngestionRunRepository(conn)
    run_id = runs.start(ref.source, "x")
    conn.execute("select pg_sleep(0.05)")
    runs.finish(run_id, "succeeded")
    assert conn.execute("select finished_at > started_at from ingestion_runs where id = %s", [run_id]).fetchone()[0]
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_price_repositories.py -v` — Expected: FAIL, `ImportError`.
- [ ] **Step 3: Implement.** Upsert en un seul ordre : `on conflict (...) do update ... where <valeurs> is distinct from excluded.<valeurs> returning (xmax = 0) as inserted` ; aucune ligne renvoyée = `unchanged`. `run_finish.sql` utilise `clock_timestamp()`.
- [ ] **Step 4: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .` — Expected: tout passe.
- [ ] **Step 5: Commit** `feat: add price and corporate action repositories`

---

### Task 4: MassiveProvider

**Files:**
- Create: `providers/massive.py`, `backend/tests/test_massive_provider.py`

**Interfaces:**
- Consumes: protocoles et types de la tâche 2.
- Produces: `MassiveError(Exception)`, `UnsupportedAsset(Exception)` (dans `providers/base.py`), `MassiveProvider(api_key: str, client: httpx.Client | None = None, base_url: str = "https://api.massive.com", sleep: Callable[[float], None] = time.sleep)` avec `name = "massive"`, `lookup`, `fetch_prices` (`request.start` et `request.end` obligatoires), `fetch_actions`.

Appels (vérifiés le 2026-12-15) :
- `GET /v2/aggs/ticker/{t}/range/1/day/{start}/{end}?adjusted=false&limit=50000` : `results[]` avec `c`, `v`, `t` (ms) ; `results` absent = aucune barre ; `status` `OK` ou `DELAYED`.
- `GET /v3/reference/splits?ticker={t}&limit=1000` : `execution_date`, `split_from`, `split_to`.
- `GET /v3/reference/tickers/{t}` : `results` avec `name`, `type` (`CS`, `ETF`), `locale` (`us`), `currency_name` (`usd`) ; ticker inconnu : HTTP 404.

- [ ] **Step 1: Write the failing tests**

```python
NOV_14 = 1763096400000

def provider(*responses, seen=None, sleeps=None):
    queue = list(responses)
    def handler(request):
        if seen is not None:
            seen.append(request)
        status, body = queue.pop(0)
        return httpx.Response(status, content=body if isinstance(body, str) else json.dumps(body))
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return MassiveProvider("secret", client, sleep=(sleeps if sleeps is not None else []).append)

WINDOW = FetchRequest(ticker="NFLX", start=date(2025, 11, 13), end=date(2025, 11, 18))

def test_bars_are_raw_exact_and_dated_in_utc():
    seen = []
    body = '{"status": "DELAYED", "results": [{"c": 1112.17, "v": 4.760713e+06, "t": %d}, {"c": 1, "t": %d}]}'
    records = list(provider((200, body % (NOV_14, NOV_14 + 86_400_000)), seen=seen).fetch_prices(WINDOW))
    assert records[0] == PriceRecord(trade_date=date(2025, 11, 14), close=Decimal("1112.17"), volume=Decimal("4760713"))
    assert records[1].volume is None
    assert seen[0].url.params["adjusted"] == "false" and seen[0].headers["Authorization"] == "Bearer secret"
    assert "secret" not in str(seen[0].url)

def test_split_ratio_is_new_shares_per_old_one():
    body = {"status": "OK", "results": [{"execution_date": "2025-11-17", "split_from": 1, "split_to": 10}]}
    assert list(provider((200, body)).fetch_actions("NFLX")) == [
        CorporateAction(ex_date=date(2025, 11, 17), action_type="split", ratio=Decimal("10"))]

def test_next_page_is_followed_and_another_host_is_refused():
    split = {"execution_date": "2004-02-12", "split_from": 1, "split_to": 2}
    first = {"status": "OK", "results": [split], "next_url": "https://api.massive.com/v3/reference/splits?cursor=a"}
    assert len(list(provider((200, first), (200, {"status": "OK", "results": [split]})).fetch_actions("NFLX"))) == 2
    seen = []
    with pytest.raises(MassiveError):
        list(provider((200, {**first, "next_url": "https://evil.test/x"}), seen=seen).fetch_actions("NFLX"))
    assert len(seen) == 1

def test_rate_limit_is_retried_three_times_then_fails():
    sleeps = []
    ok = (200, {"status": "OK"})
    assert list(provider((429, {}), (429, {}), ok, sleeps=sleeps).fetch_prices(WINDOW)) == []
    assert sleeps == [20, 20]
    with pytest.raises(MassiveError) as error:
        list(provider(*[(429, {})] * 4).fetch_prices(WINDOW))
    assert "secret" not in str(error.value)

def details(kind="CS", locale="us"):
    result = {"ticker": "NFLX", "name": "NetFlix Inc", "type": kind, "locale": locale, "currency_name": "usd"}
    return 200, {"status": "OK", "results": result}

def test_lookup_maps_types_and_refuses_the_rest():
    assert provider(details()).lookup("NFLX").asset_type == "STOCK"
    assert provider((404, {"status": "NOT_FOUND"})).lookup("ZZZZ") is None
    for response in (details(kind="WARRANT"), details(locale="global")):
        with pytest.raises(UnsupportedAsset):
            provider(response).lookup("NFLX")
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_massive_provider.py -v` — Expected: FAIL, `ModuleNotFoundError`.
- [ ] **Step 3: Implement** un seul `_get` pour les trois appels (en-tête, 429, erreurs réseau et HTTP levées `from
  None` sans URL, `json.loads(..., parse_float=Decimal)`, contrôle de l'hôte de `next_url`). `country="USA"`,
  `currency="USD"`. `trade_date` = date UTC de `t` : Massive horodate à 04:00 ou 05:00 UTC, mais à 02:00 UTC les barres
  récentes (la veille à New York).
- [ ] **Step 4: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .` — Expected: tout passe.
- [ ] **Step 5: Commit** `feat: add Massive provider for prices, splits and asset lookup`

---

### Task 5: PriceService

**Files:**
- Create: `prices/__init__.py`, `prices/service.py`, `backend/tests/test_price_service.py`

**Interfaces:**
- Consumes: tâches 2 à 4.
- Produces:
  - `UnknownTicker(Exception)`, `SyncFailure(ticker: str, error: str)`
  - `PriceService(assets, sources, prices, actions, runs, directory, price_provider, action_provider, transaction: Callable[[], AbstractContextManager], clock: Callable[[], datetime])`
  - `add(ticker: str) -> SyncResult` ; `refresh(ticker: str | None = None) -> list[SyncResult | SyncFailure]`

Règles :
- Ticker mis en majuscules. Actif existant d'un autre type que `STOCK`/`ETF` : `UnsupportedAsset`, aucun appel. Ticker inconnu (`lookup` renvoie `None`, ou `refresh` d'un actif absent) : `UnknownTicker`, sans ligne `ingestion_runs`.
- Fenêtre : de aujourd'hui moins 731 jours à hier, « aujourd'hui » étant la date de `clock()` à New York. Toute barre datée d'aujourd'hui ou après est ignorée.
- Les deux lectures chez le fournisseur sont **terminées avant toute écriture**. Création de l'actif, cours et splits dans une seule `transaction()`. La ligne `ingestion_runs` (périmètre `"{ticker} prices+splits"`) est ouverte avant, et reste `failed` en cas d'erreur.
- Liste de splits vide alors que la base en a : aucune suppression, avertissement `"no splits returned, existing ones kept"`. Aucune barre reçue : avertissement `"no prices returned"`.
- `refresh` sans ticker traite `list_tracked()` ; un échec donne un `SyncFailure` et n'arrête pas la suite.

- [ ] **Step 1: Write the failing tests**

```python
NOW = datetime(2025, 11, 19, 15, tzinfo=UTC)
INFO = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD")

def bar(day, close="100"):
    return PriceRecord(trade_date=date(2025, 11, day), close=Decimal(close), volume=Decimal("10"))

def split(day):
    return CorporateAction(ex_date=date(2025, 11, day), action_type="split", ratio=Decimal("10"))

class FakeMarket:
    name = "massive"

    def __init__(self, bars=(), splits=(), info=INFO, error=None):
        self.bars, self.splits, self.info, self.error, self.calls = list(bars), list(splits), info, error, []

    def lookup(self, ticker):
        self.calls.append(ticker)
        return self.info

    def fetch_prices(self, request):
        self.calls.append(request)
        return iter(self.bars)

    def fetch_actions(self, ticker):
        if self.error:
            raise self.error
        return iter(self.splits)

def make_service(conn, market):
    return PriceService(
        PostgresAssetRepository(conn), PostgresSourceRepository(conn), PostgresPriceRepository(conn),
        PostgresCorporateActionRepository(conn), PostgresIngestionRunRepository(conn), market, market, market,
        conn.transaction, lambda: NOW)

def count(conn, table):
    return conn.execute(f"select count(*) from {table}").fetchone()[0]

def test_add_creates_the_asset_and_loads_complete_days_only(conn):
    market = FakeMarket([bar(18), bar(19)], [split(17)])
    result = make_service(conn, market).add("zzt")
    assert (result.ticker, result.prices_inserted, result.actions_inserted) == ("ZZT", 1, 1)
    assert (market.calls[1].start, market.calls[1].end) == (date(2023, 11, 19), date(2025, 11, 18))

def test_second_refresh_changes_nothing(conn):
    service = make_service(conn, FakeMarket([bar(14), bar(18)], [split(17)]))
    service.add("ZZT")
    [again] = service.refresh("ZZT")
    assert (again.prices_inserted, again.prices_updated, again.actions_inserted, again.actions_deleted) == (0, 0, 0, 0)
    assert count(conn, "price_revisions") == 0

def test_vanished_bar_is_kept_and_correction_is_audited(conn):
    make_service(conn, FakeMarket([bar(14), bar(18)])).add("ZZT")
    [result] = make_service(conn, FakeMarket([bar(18, "101")])).refresh("ZZT")
    assert (result.prices_updated, count(conn, "prices"), count(conn, "price_revisions")) == (1, 2, 1)

def test_moved_split_leaves_one_row(conn):
    make_service(conn, FakeMarket([bar(14)], [split(17)])).add("ZZT")
    [result] = make_service(conn, FakeMarket([bar(14)], [split(24)])).refresh("ZZT")
    assert (result.actions_inserted, result.actions_deleted) == (1, 1)
    assert (count(conn, "corporate_actions"), count(conn, "corporate_action_revisions")) == (1, 1)

def test_empty_answers_erase_nothing_and_warn(conn):
    make_service(conn, FakeMarket([bar(14)], [split(17)])).add("ZZT")
    [result] = make_service(conn, FakeMarket()).refresh("ZZT")
    assert result.warnings == ("no prices returned", "no splits returned, existing ones kept")
    assert (count(conn, "prices"), count(conn, "corporate_actions")) == (1, 1)

def test_failure_while_fetching_leaves_no_asset_and_a_failed_run(conn):
    with pytest.raises(MassiveError):
        make_service(conn, FakeMarket([bar(14)], error=MassiveError("down"))).add("ZZT")
    assert conn.execute("select count(*) from assets where ticker = 'ZZT'").fetchone()[0] == 0
    assert conn.execute("select status, error from ingestion_runs").fetchall() == [("failed", "down")]

def test_unknown_ticker_leaves_no_trace(conn):
    with pytest.raises(UnknownTicker):
        make_service(conn, FakeMarket(info=None)).add("ZZT")
    assert count(conn, "ingestion_runs") == 0

def test_macro_asset_is_refused_without_any_call(conn):
    market = FakeMarket()
    with pytest.raises(UnsupportedAsset):
        make_service(conn, market).add("us_gdp")
    assert market.calls == []

def test_one_failing_stock_does_not_stop_the_others(conn):
    make_service(conn, FakeMarket([bar(14)])).add("ZZA")
    make_service(conn, FakeMarket([bar(14)], info=INFO.model_copy(update={"ticker": "ZZB"}))).add("ZZB")

    class FailsOnZZA(FakeMarket):
        def fetch_prices(self, request):
            if request.ticker == "ZZA":
                raise MassiveError("down")
            return super().fetch_prices(request)

    results = make_service(conn, FailsOnZZA([bar(14)])).refresh()
    assert [type(r).__name__ for r in results] == ["SyncFailure", "SyncResult"]
```

Le service crée l'actif avec le ticker demandé, pas avec celui que renvoie `lookup` (le test ci-dessus en dépend pour `ZZA`).

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_price_service.py -v` — Expected: FAIL, `ModuleNotFoundError`.
- [ ] **Step 3: Implement** `PriceService`.
- [ ] **Step 4: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .` — Expected: tout passe.
- [ ] **Step 5: Commit** `feat: add price service with split synchronisation`

---

### Task 6: Commandes et preuve réelle

**Files:**
- Create: `market.py`, `backend/tests/test_market_cli.py`
- Modify: `wiring.py`, `.env.example` (`MASSIVE_API_KEY=`), `README.md`, `docs/STATUS.md`, `docs/ROADMAP.md`

**Interfaces:**
- Produces: `build_price_service(conn: psycopg.Connection, provider: MassiveProvider) -> PriceService` ; `python -m meridian.market add <TICKER>` et `refresh [<TICKER>]` ; `parse_args(argv) -> argparse.Namespace` (`command`, `ticker`) ; `main(argv) -> int` (0 succès, 1 au moins un échec, 2 variable `DATABASE_URL` ou `MASSIVE_API_KEY` absente).

- [ ] **Step 1: Write the failing tests**

```python
def test_parse_args():
    assert (parse_args(["add", "NFLX"]).command, parse_args(["add", "NFLX"]).ticker) == ("add", "NFLX")
    assert parse_args(["refresh"]).ticker is None
    with pytest.raises(SystemExit):
        parse_args(["add"])

def test_missing_key_is_reported(monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    assert main(["refresh"]) == 2
    assert "MASSIVE_API_KEY" in capsys.readouterr().err
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_market_cli.py -v` — Expected: FAIL, `ModuleNotFoundError`.
- [ ] **Step 3: Implement** comme `ingest.py`, avec `psycopg.connect(dsn, autocommit=True)` pour que chaque action soit validée séparément. Une ligne par résultat : ticker, compteurs, avertissements.
- [ ] **Step 4: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .` — Expected: tout passe.
- [ ] **Step 5: Preuve sur données réelles**, depuis la racine :

```bash
set -a; source .env; set +a; docker compose up -d --wait db; dbmate up
export PYTHONPATH=backend/src
backend/.venv/bin/python -m meridian.market add NFLX
backend/.venv/bin/python -m meridian.market refresh NFLX
docker compose exec -T db psql -U meridian -d meridian -c "select p.close from prices p join assets a on a.id = p.asset_id where a.ticker = 'NFLX' and trade_date = '2025-11-14'" -c "select ex_date, ratio from corporate_actions order by ex_date" -c "select count(*) from price_revisions"
```

Expected: environ 500 cours ; second passage à 0 inséré et 0 modifié ; clôture 1112.17 ; split `2025-11-17` ratio 10 ; 0 révision. Sinon, s'arrêter et comprendre avant de continuer.

- [ ] **Step 6: Documents** : README (les deux commandes), `ROADMAP.md` (2a « Livré »), `STATUS.md` (prochaine action : brainstormer 2b).
- [ ] **Step 7: Commit** `feat: add market commands to add and refresh stocks`
