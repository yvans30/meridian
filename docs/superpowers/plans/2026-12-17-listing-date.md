# Date de première cotation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ne jamais charger de prix ni de split antérieur à la première cotation d'un actif, et nettoyer ceux déjà en base (SPCX).

**Architecture:** une colonne `assets.listed_on` remplie par `MassiveProvider.lookup` (champ `list_date`). `PriceService` borne la fenêtre de prix, rattrape les actifs sans date au premier `refresh`, et supprime ce qui précède la date (archivé par les triggers d'audit existants).

**Tech Stack:** Python 3.12, PostgreSQL 16, psycopg 3, Pydantic 2, dbmate, pytest, testcontainers.

**Spec:** `docs/superpowers/specs/2026-12-17-listing-date-design.md`.

## Global Constraints

- Pas d'ORM. SQL dans `db/migrations/` et `backend/src/meridian/sql/`. Les migrations existantes ne sont pas modifiées.
- Tests sans réseau, sur PostgreSQL jetable (Docker doit tourner). Lancés depuis `backend/` avec `.venv/bin/pytest`.
- Style : commentaires rares, lignes remplies jusqu'à 120 colonnes, pas de formateur automatique. `.venv/bin/ruff check .` propre.
- Code et noms en anglais. Messages de commit courts, à l'impératif, **sans aucune mention d'IA ni trailer**.
- `MASSIVE_API_KEY` ne figure jamais dans une URL, un message d'erreur ou un commit.

## Review Focus

- Actif coté aujourd'hui : aucune requête de prix, pas d'erreur, `no prices returned` (tâche 4).
- Massive ne donne pas de date : aucune coupure, avertissement `no listing date` (tâche 4).
- `lookup` en panne pendant un `refresh` : le run est `failed`, rien n'est écrit (tâche 4).
- `list_date` mal formée : `MassiveError`, pas une `ValueError` brute (tâche 2).
- Deux `refresh` de suite : un seul `lookup` (tâche 4).

---

### Task 1: Colonne `listed_on` et repository d'actifs

**Files:**
- Create: `db/migrations/20261217000001_add_assets_listed_on.sql`
- Modify: `backend/src/meridian/domain/models.py` (`Asset`, `AssetInfo`), `backend/src/meridian/repositories/ports.py`,
  `backend/src/meridian/repositories/postgres.py`, `backend/src/meridian/sql/asset_by_ticker.sql`,
  `asset_create.sql`, `asset_tracked.sql`
- Create: `backend/src/meridian/sql/asset_set_listed_on.sql`
- Test: `backend/tests/test_price_repositories.py`

**Interfaces:**
- Produces: `Asset.listed_on: date | None = None`, `AssetInfo.listed_on: date | None = None`,
  `AssetRepository.set_listed_on(asset_id: int, day: date) -> None`. Les trois requêtes d'actifs renvoient `listed_on`.

- [ ] **Step 1: Write the failing test** dans `test_price_repositories.py`

```python
def test_listing_date_is_stored_read_and_set_later(conn, ref):
    assets = PostgresAssetRepository(conn)
    info = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD",
                     listed_on=date(2026, 6, 12))
    created = assets.create(info)
    assert created.listed_on == date(2026, 6, 12)
    assert assets.get_by_ticker("ZZT").listed_on == date(2026, 6, 12)
    assert [a.listed_on for a in assets.list_tracked() if a.ticker == "ZZT"] == [date(2026, 6, 12)]
    assert assets.get_by_ticker("TST").listed_on is None
    assets.set_listed_on(ref.asset, date(2020, 1, 2))
    assert assets.get_by_ticker("TST").listed_on == date(2020, 1, 2)
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_price_repositories.py -k listing -v`. Expected: FAIL (`listed_on` inconnu).
- [ ] **Step 3: Migration** `alter table assets add column listed_on date;` avec son `-- migrate:down`
  (`alter table assets drop column listed_on;`). Appliquer avec `dbmate up` seulement à la tâche 5.
- [ ] **Step 4: Implement** les deux champs de modèle, les trois `select`/`returning` avec `listed_on`,
  `asset_create.sql` insère `%(listed_on)s`, `asset_set_listed_on.sql` (`update assets set listed_on = %(day)s where id = %(asset_id)s`),
  `PostgresAssetRepository.set_listed_on` et le protocole.
- [ ] **Step 5: Run** `.venv/bin/pytest -q`. Expected: tout PASS.
- [ ] **Step 6: Commit** `git commit -m "feat: add the listing date to assets"`

### Task 2: `lookup` lit `list_date`

**Files:**
- Modify: `backend/src/meridian/providers/massive.py` (`lookup`)
- Test: `backend/tests/test_massive_provider.py`

**Interfaces:**
- Consumes: `AssetInfo.listed_on` (tâche 1).
- Produces: `MassiveProvider.lookup(ticker)` renvoie `AssetInfo` avec `listed_on` (`None` si le champ manque).

- [ ] **Step 1: Write the failing test**

```python
def test_lookup_reads_the_listing_date():
    status, body = details()
    body["results"]["list_date"] = "2026-06-12"
    assert provider((status, body)).lookup("NFLX").listed_on == date(2026, 6, 12)
    assert provider(details()).lookup("NFLX").listed_on is None


def test_a_malformed_listing_date_is_a_massive_error():
    status, body = details()
    body["results"]["list_date"] = "soon"
    with pytest.raises(MassiveError, match="list_date"):
        provider((status, body)).lookup("NFLX")
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_massive_provider.py -k listing -v`. Expected: FAIL.
- [ ] **Step 3: Implement** : `date.fromisoformat(details["list_date"])` si présent ; une `ValueError` devient
  `MassiveError(f"Massive {label} returned an invalid list_date")`.
- [ ] **Step 4: Run** `.venv/bin/pytest tests/test_massive_provider.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: read the listing date from Massive"`

### Task 3: Suppression des lignes antérieures à une date

**Files:**
- Create: `backend/src/meridian/sql/price_delete_before.sql`, `backend/src/meridian/sql/action_delete_before.sql`
- Modify: `backend/src/meridian/repositories/ports.py`, `backend/src/meridian/repositories/postgres.py`
- Test: `backend/tests/test_price_repositories.py`

**Interfaces:**
- Produces: `PriceRepository.delete_before(asset_id: int, day: date) -> int` et
  `CorporateActionRepository.delete_before(asset_id: int, day: date) -> int` : suppriment les lignes de cet actif
  strictement antérieures à `day`, quelle que soit la source, et renvoient leur nombre.

- [ ] **Step 1: Write the failing test**

```python
def test_delete_before_removes_older_rows_of_that_asset_only_and_audits_them(conn, ref):
    prices, actions = PostgresPriceRepository(conn), PostgresCorporateActionRepository(conn)
    other = conn.execute(
        "insert into assets (ticker, name, asset_type) values ('TST2', 'Other', 'STOCK') returning id").fetchone()[0]
    for asset in (ref.asset, other):
        for day in (date(2025, 3, 3), date(2025, 3, 4), date(2025, 3, 5)):
            prices.upsert(asset, ref.source, record("100", day))
        for day in (date(2025, 3, 3), date(2025, 3, 5)):
            actions.upsert(asset, ref.source, split(day))
    assert prices.delete_before(ref.asset, date(2025, 3, 5)) == 2
    assert actions.delete_before(ref.asset, date(2025, 3, 5)) == 1
    assert conn.execute("select count(*) from prices where asset_id = %s", [other]).fetchone()[0] == 3
    assert conn.execute("select count(*) from price_revisions where operation = 'delete'").fetchone()[0] == 2
    assert conn.execute("select count(*) from corporate_action_revisions").fetchone()[0] == 1
```

- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_price_repositories.py -k delete_before -v`. Expected: FAIL.
- [ ] **Step 3: Implement** deux `delete ... where asset_id = %(asset_id)s and <date> < %(day)s` (colonnes `trade_date`
  et `ex_date`), appelés via `self._conn.execute(load_sql(...), params).rowcount`, comme `delete_missing`.
- [ ] **Step 4: Run** `.venv/bin/pytest tests/test_price_repositories.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: delete prices and splits before a date"`

### Task 4: `PriceService` borne la fenêtre, rattrape et nettoie

**Files:**
- Modify: `backend/src/meridian/prices/service.py`, `backend/src/meridian/domain/models.py` (`SyncResult`),
  `backend/src/meridian/market.py` (`describe`)
- Test: `backend/tests/test_price_service.py`, `backend/tests/test_market_cli.py`

**Interfaces:**
- Consumes: `AssetInfo.listed_on`, `Asset.listed_on`, `AssetRepository.set_listed_on`, les deux `delete_before`.
- Produces: `SyncResult.prices_deleted: int = 0` ; `PriceService._listing_date(asset: Asset | AssetInfo) -> date | None`
  (la date de l'actif si elle est connue, sinon un `lookup` du fournisseur, `None` si Massive n'en donne pas) ;
  `_fetch(ticker: str, listed_on: date | None)` ; `_store(..., listed_on: date | None)`.

Dans `_sync`, le `_listing_date` est appelé **dans le `try`** (un échec est tracé `failed`). Début de fenêtre =
`max(aujourd'hui − HISTORY, listed_on)` ; si le début dépasse la fin, `fetch_prices` n'est pas appelé (`bars = []`,
donc l'avertissement `no prices returned` existant). Les splits d'`ex_date < listed_on` sont écartés avant écriture.
Dans la transaction : `set_listed_on` si l'actif existait sans date, puis `delete_before` pour les prix et les
splits ; `actions_deleted` additionne `delete_missing` et `delete_before`. Sans date : avertissement `no listing date`.

- [ ] **Step 1: Write the failing tests** dans `test_price_service.py` (`INFO` reste sans date ; `FakeMarket(info=...)`)

```python
LISTED = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD",
                   listed_on=date(2025, 11, 10))


def test_the_window_starts_at_the_listing_date_and_the_asset_remembers_it(conn):
    market = FakeMarket([bar(18)], info=LISTED)
    make_service(conn, market).add("ZZT")
    assert market.calls[1].start == date(2025, 11, 10)
    assert conn.execute("select listed_on from assets where ticker = 'ZZT'").fetchone()[0] == date(2025, 11, 10)


def test_an_asset_listed_today_asks_for_no_prices(conn):
    market = FakeMarket(info=LISTED.model_copy(update={"listed_on": date(2025, 11, 19)}))
    result = make_service(conn, market).add("ZZT")
    assert not any(isinstance(call, FetchRequest) for call in market.calls)
    assert "no prices returned" in result.warnings


def test_a_missing_listing_date_cuts_nothing_and_warns(conn):
    market = FakeMarket([bar(18)])
    result = make_service(conn, market).add("ZZT")
    assert market.calls[1].start == date(2023, 11, 19) and "no listing date" in result.warnings


def test_refresh_backfills_the_date_once_then_cleans_what_came_before(conn):
    make_service(conn, FakeMarket([bar(5), bar(12), bar(18)], [split(5), split(17)])).add("ZZT")
    market = FakeMarket([bar(12), bar(18)], [split(5), split(17)], info=LISTED.model_copy(
        update={"listed_on": date(2025, 11, 10)}))
    [result] = make_service(conn, market).refresh("ZZT")
    assert (result.prices_deleted, result.actions_deleted) == (1, 1)
    assert (count(conn, "prices"), count(conn, "price_revisions"), count(conn, "corporate_actions")) == (2, 1, 1)
    make_service(conn, market).refresh("ZZT")
    assert [call for call in market.calls if isinstance(call, str)] == ["ZZT"]


def test_a_lookup_failure_during_refresh_fails_the_run_and_writes_nothing(conn):
    make_service(conn, FakeMarket([bar(18)])).add("ZZT")

    class LookupDown(FakeMarket):
        def lookup(self, ticker):
            raise MassiveError("down")

    with pytest.raises(MassiveError):
        make_service(conn, LookupDown([bar(18, "101")])).refresh("ZZT")
    assert conn.execute("select status from ingestion_runs order by id desc").fetchone() == ("failed",)
    assert count(conn, "price_revisions") == 0
```

  Importer `FetchRequest`. Dans `test_market_cli.py`, la ligne attendue devient
  `"ZZA: prices 5 inserted, 1 updated, 0 deleted; splits 2 inserted, 0 updated, 3 deleted; "`.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_price_service.py tests/test_market_cli.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** comme décrit ci-dessus ; `describe` ajoute `, {prices_deleted} deleted` à la partie prix.
- [ ] **Step 4: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .`. Expected: tout PASS, ruff propre.
- [ ] **Step 5: Commit** `git commit -m "feat: bound prices at the listing date and clean what precedes it"`

### Task 5: Documentation et données réelles

**Files:**
- Modify: `docs/DECISIONS.md` (D27), `docs/diagrams/data-model.md`, `docs/STATUS.md`

- [ ] **Step 1: Documenter** D27 (colonne `listed_on`, nettoyage par la synchronisation, symbole réattribué comme
  limite connue), ajouter `listed_on` à l'entité `assets` du diagramme, mettre à jour `STATUS.md` (retirer rien d'autre).
- [ ] **Step 2: Appliquer sur la vraie base, après accord de l'utilisateur** car cela supprime des lignes :
  `dbmate up`, puis `python -m meridian.market refresh SPCX`. Attendu : `prices ... 325 deleted` (nombre à
  recontrôler), puis
  `psql "$DATABASE_URL" -c "select min(trade_date) from prices where asset_id = 12"` renvoie `2026-06-12`, et
  `select count(*) from price_revisions where operation = 'delete'` croît d'autant.
- [ ] **Step 3: Commit** `git commit -m "docs: record the listing date decision"`
