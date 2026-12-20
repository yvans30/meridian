# Fondamentaux US, livraison 1 : ingestion EDGAR et lignes SQL

> **Pour l'exécutant :** exécution directe dans la session (comme les livraisons précédentes), tests d'abord, puis une
> relecture finale par un sous-agent `fable`. Les étapes utilisent des cases à cocher.

**But :** charger les six chiffres publiés depuis SEC EDGAR et les rendre lisibles dans la matrice (22 lignes SQL,
CLI `python -m meridian.matrix`), sans API ni écran.

**Architecture :** `EdgarClient` (HTTP) + `normalize` (fonction pure) composés par `EdgarProvider`, qui respecte
`ObservationProvider` ; `IngestionService` inchangé. Lecture : fonctions SQL `fund_quarters` et `fund_ttm`, puis un
fichier SQL par ligne (D21).

**Pile :** PostgreSQL 16 (dbmate), Python 3.14, psycopg 3, httpx, Pydantic 2, pytest + testcontainers (Docker requis).

**Spec :** `docs/superpowers/specs/2026-12-20-fundamentals-design.md`. Ticket #13 ; livraison 2 (API et écran) à part.

## Contraintes globales

- Lignes ≤ 120 colonnes, SQL compris. Commentaires rares et courts. Code, noms et messages en anglais.
- Travail sur `main`, pas de branche. Commits Conventional Commits avec `Refs #13` en pied (pas de `Closes` : le
  ticket se ferme à la livraison 2). **Aucune mention de Claude ni d'IA dans un message de commit, aucun trailer
  `Co-Authored-By` ni lien de session** (consigne de l'utilisateur, prioritaire sur l'attribution par défaut).
- Ne jamais afficher le contenu de `.env`. N'arrêter que les programmes qu'on a lancés.
- `ObservationProvider.fetch(request) -> Iterable[NormalizedRecord]` et `IngestionService` ne changent pas.
- `published_at` = date de dépôt (`filed`) à minuit UTC. Métriques : `REVENUE`, `NET_INCOME`, `EPS_DILUTED`,
  `OPERATING_INCOME`, `OPERATING_CASH`, `CAPEX`, nature `flow`, agrégation `LAST` (choix : la contrainte existante
  suffit, aucune ligne n'utilise cette colonne).
- Tests de lignes SQL sur données de test écrites à la main ; tests de `normalize` sur extraits **réels** enregistrés.

## Points de vigilance (Review Focus)

Chacun a son test dans la tâche indiquée.

1. Split **entre la fin de période et le dépôt** : le chiffre déposé après le split n'est pas divisé (tâche 5).
2. **Deux splits** consécutifs : facteur = produit ; regroupement (ratio < 1) multiplie (tâche 5).
3. **Apple** : même chiffre sous deux noms, dépôt le plus ancien retenu, pas la priorité (tâche 2).
4. **Exercice de 52/53 semaines** (370 jours) et comparaison à un an avec écart de dates (tâches 2 et 6).
5. **ETF ou action sans faits** : aucune ligne « Fondamentaux », aucune erreur (tâche 7).
6. Base ≤ 0 pour une variation sur un an : valeur vide (tâche 6).

## Fichiers

- Créer `db/migrations/20261221000001_create_fundamentals.sql`, `20261221000002_create_fundamentals_functions.sql`.
- Créer `backend/src/meridian/providers/edgar.py`, `backend/src/meridian/ingest_edgar.py`,
  `backend/src/meridian/sql/matrix/fund_*.sql` (22 fichiers).
- Modifier `repositories/ports.py` et `postgres.py` (`CompanyRepository`), `domain/models.py` (`CellMark`,
  `MatrixRow.marks`), `timeline/service.py`, `matrix.py`, `.env.example`, `README.md`, `docs/`.
- Tests : `tests/test_edgar_normalize.py`, `test_edgar_provider.py`, `test_ingest_edgar_cli.py`,
  `test_fundamentals_schema.py`, `test_fund_functions.py`, `test_matrix_fundamental_rows.py`, plus
  `tests/fixtures/edgar_nflx.json`, `edgar_aapl.json`.

---

### Tâche 1 : schéma et données de référence

**Produit :** tables `asset_identifiers(asset_id, scheme, value, primary key (asset_id, scheme))` et
`asset_fiscal_calendar(asset_id primary key, fiscal_year_end char(4))` ; source `sec_edgar` ; six métriques.

- [ ] **Étape 1 :** écrire `test_fundamentals_schema.py` : les six métriques existent (nature `flow`) ; la source
  `sec_edgar` existe ; insérer deux fois `(asset, 'cik')` lève `UniqueViolation` ; deux actions peuvent porter le même
  CIK (GOOG, GOOGL) ; `fiscal_year_end` refuse `'12-31'` (`check (fiscal_year_end ~ '^[0-9]{4}$')`).
- [ ] **Étape 2 :** `pytest backend/tests/test_fundamentals_schema.py` → échec (tables absentes).
- [ ] **Étape 3 :** écrire la migration avec sections `migrate:up` et `migrate:down`.
- [ ] **Étape 4 :** relancer → réussite, puis la suite complète (`pytest` dans `backend/`).
- [ ] **Étape 5 :** `git commit -m "feat: add identifiers, fiscal calendar and fundamental metrics" -m "Refs #13"`.

### Tâche 2 : `normalize`, la fonction pure

**Produit :** dans `providers/edgar.py` :
`CONCEPTS: dict[str, tuple[str, ...]]` (listes de la spec), `class Normalized(Frozen)` avec
`records: tuple[NormalizedRecord, ...]` et `missing: tuple[str, ...]`, et
`normalize(ticker: str, companyfacts: dict) -> Normalized`.

Algorithme : par métrique, rassembler les faits de tous les concepts de la liste (unité `USD`, `USD/shares` pour le
BPA), écarter ceux sans `start`, d'un formulaire autre que `10-K`/`10-Q`, ou de durée hors 80 à 100, 150 à 200,
250 à 290, 350 à 380 jours ; par `(start, end)` garder le fait au `filed` le plus ancien (départage : ordre de la
liste) ; `missing` = métriques sans aucun fait.

- [ ] **Étape 1 :** générer `tests/fixtures/edgar_nflx.json` et `edgar_aapl.json` depuis des réponses `companyfacts`
  réelles, en gardant les six métriques (tous leurs concepts) et, pour Apple, les années 2017 à 2019 et 2025.
- [ ] **Étape 2 :** écrire `test_edgar_normalize.py` :
  - NFLX : un seul enregistrement `REVENUE` pour `2025-01-01 → 2025-03-31`, valeur `10542801000`, publié
    `2025-04-18` (le comparatif de 2026 est écarté) ;
  - NFLX : `EPS_DILUTED` du même trimestre = `6.61`, publié `2025-04-18` ;
  - NFLX : l'année `2025-01-01 → 2025-12-31` (`REVENUE`) est publiée `2026-01-23`, **aucun** enregistrement
    `2025-10-01 → 2025-12-31` ;
  - Apple : `REVENUE` `2017-10-01 → 2017-12-30` = `88293000000`, publié `2018-02-02` (ancien concept, pas 2019) ;
  - Apple : l'exercice `2016-09-25 → 2017-09-30` (370 jours) est conservé ;
  - faits synthétiques sans `OperatingIncomeLoss` : `"OPERATING_INCOME" in missing` ;
  - un fait de formulaire `8-K` ou de durée 30 jours est ignoré ; aucun doublon `(métrique, début, fin)` ;
  - `published_at` est minuit UTC du jour de dépôt.
- [ ] **Étape 3 :** lancer → échec. **Étape 4 :** implémenter. **Étape 5 :** lancer → réussite.
- [ ] **Étape 6 :** `git commit -m "feat: normalize SEC company facts" -m "Refs #13"`.

### Tâche 3 : client HTTP et fournisseur

**Consomme :** `normalize`. **Produit :**
`EdgarClient(user_agent: str, client: httpx.Client | None = None, base_url="https://data.sec.gov")` avec
`company_facts(cik: int) -> dict`, `submissions(cik: int) -> dict`, `ticker_index() -> dict[str, int]`
(`https://www.sec.gov/files/company_tickers.json`) ; `EdgarError(Exception)` ;
`EdgarProvider(client: EdgarClient, cik: int)` avec `name = "sec_edgar"`, `publishes_exact_dates = True`,
`fetch(request) -> Iterator[NormalizedRecord]` et `missing: tuple[str, ...]` renseigné après `fetch`.

- [ ] **Étape 1 :** `test_edgar_provider.py` (httpx `MockTransport`, comme `test_fred_provider.py`) : l'en-tête
  `User-Agent` est celui fourni ; `fetch` rend les enregistrements de la fixture NFLX et `missing == ()` ;
  CIK rempli sur 10 chiffres dans l'URL (`CIK0001065280`) ; un statut 404 ou 500 lève `EdgarError` sans le
  User-Agent dans le message ; `ticker_index()` renvoie `{"NFLX": 1065280, ...}` ; une erreur réseau lève
  `EdgarError`.
- [ ] **Étapes 2 à 4 :** échec, implémentation, réussite. **Étape 5 :** commit
  `feat: add the EDGAR client and provider` (`Refs #13`).

### Tâche 4 : identifiants, commande d'ingestion

**Consomme :** `EdgarClient`, `EdgarProvider`, `build_ingestion_service`. **Produit :**
`CompanyRepository` (port et `PostgresCompanyRepository(conn)`) : `cik(ticker: str) -> int | None`,
`save_cik(ticker: str, cik: int) -> None`, `save_fiscal_year_end(ticker: str, mmdd: str) -> None` ;
`python -m meridian.ingest_edgar TICKER`.

Flux : variable `SEC_USER_AGENT` et `DATABASE_URL` obligatoires (code 2 sinon, message sans valeur) ; CIK lu en
base, sinon `ticker_index()` puis `save_cik` (ticker inconnu → code 1, « not in the SEC ticker file ») ;
`submissions` → `save_fiscal_year_end(ticker, fiscalYearEnd)` ; `IngestionService.run` ; afficher
`run N: X inserted, Y skipped` et, sur stderr, un `warning: REVENUE missing for XOM` par métrique manquante.

- [ ] **Étape 1 :** tests : dépôt `CompanyRepository` (aller-retour du CIK, deux tickers de même CIK, fin d'exercice
  écrasée à la seconde écriture) ; CLI avec transport simulé (calqué sur `test_ingest_cli.py`) : première exécution
  insère, **deuxième exécution 0 inséré** ; variable absente → code 2 ; avertissement affiché pour une métrique
  absente ; le User-Agent n'apparaît dans aucune sortie.
- [ ] **Étapes 2 à 4 :** échec, implémentation (ajouter `SEC_USER_AGENT=` factice à `.env.example`), réussite.
- [ ] **Étape 5 :** commit `feat: ingest company facts from EDGAR` (`Refs #13`).

### Tâche 5 : `fund_quarters` et l'ajustement des splits

**Produit** (migration `…0002`) :
`split_factor(p_asset_id int, p_published date, p_today date) returns numeric` = produit des `ratio` des splits avec
`p_published < ex_date <= p_today`, 1 sinon ;
`fund_quarters(p_asset_id int, p_code text, p_as_of date, p_today date) returns table (period_end date, value numeric,
published_at date)` : tous les trimestres connus à `p_as_of` (`published_at::date <= p_as_of`, dernière version
publiée avant cette date). Trimestre = fait de 80 à 100 jours ; sinon cumul moins le cumul qui commence au même jour et
finit environ 3 mois plus tôt (±10 jours), daté du dépôt le plus récent des deux ; T4 = année moins cumul 9 mois ; pas
de trimestre dérivé pour `EPS_DILUTED`. Valeurs de `EPS_DILUTED` divisées par `split_factor`.
`fiscal_label(p_period_end date, p_fiscal_year_end text) returns text` (`'T4 2025'`) : fin de mois proche =
`date_trunc('month', p_period_end + 15) - 1 jour` ; année = année de cette date, plus 1 si son mois dépasse celui de
`fiscal_year_end` ; trimestre = `ceil(((mois - mois_fin_exercice - 1) mod 12 + 1) / 3)`.

Helpers de test dans `tests/helpers.py` : `add_fact(conn, ticker, code, start, end, value, published)` (source
`sec_edgar`) ; `add_stock` existe déjà.

- [ ] **Étape 1 :** `test_fund_functions.py` :
  - trimestre direct publié ⇒ une ligne, valeur et date du fait ;
  - T4 = année − 9 mois, daté du dépôt du 10-K (NFLX : `45183036000 − 33132274000 = 12050762000`) ;
  - Q1 : le cumul de 90 jours **est** le trimestre ; Q2 sans fait de 90 jours = 6 mois − Q1 ;
  - un fait publié après `p_as_of` n'apparaît pas (colonne avant dépôt : aucun trimestre) ;
  - `EPS_DILUTED` : pas de T4 ;
  - **split entre fin de période et dépôt** : BPA `6.00` publié le 2025-10-22, split 10 le 2025-10-10 → reste `6.00` ;
  - split après dépôt : `6.61` publié 2025-04-18, split 10 le 2025-11-17 → `0.661` ;
  - **deux splits** (2 puis 10 après la publication) → divisé par 20 ; ratio `0.1` (regroupement) → multiplié par 10 ;
  - `fiscal_label('2025-12-31','1231') = 'T4 2025'`, `fiscal_label('2025-12-27','0927') = 'T1 2026'`,
    `fiscal_label('2025-09-27','0927') = 'T4 2025'`.
- [ ] **Étapes 2 à 4 :** échec, migration, réussite (suite complète). **Étape 5 :** commit
  `feat: derive quarters and adjust per-share facts for splits` (`Refs #13`).

### Tâche 6 : `fund_ttm` et variation sur un an

**Consomme :** `fund_quarters`. **Produit :**
`fund_ttm(p_asset_id int, p_code text, p_as_of date, p_today date) returns table (period_end date, value numeric,
published_at date)` = dernière année connue + dernier cumul de l'exercice en cours − le même cumul un an plus tôt
(fins de période à ±7 jours, ajustement de split identique) ; sans cumul en cours, la dernière année ; sans cumul de
l'an passé, aucune ligne. `fund_yoy(p_asset_id int, p_code text, p_as_of date, p_today date) returns table
(period_end date, value numeric, published_at date)` : dernier trimestre divisé par le trimestre un an plus tôt (±7
jours) moins 1, en pourcentage, vide si la base est ≤ 0.

- [ ] **Étape 1 :** tests : TTM = année + cumul 9 mois − cumul 9 mois de l'an passé (valeurs choisies à la main) ;
  juste après le 10-K, TTM = année ; cumul de l'an passé absent → aucune ligne ; exercice de 370 jours accepté ;
  YoY `+20 %` pour 120 contre 100 ; **base négative ou nulle → aucune valeur** ; exercice à fin décalée (Apple
  `2025-12-27` contre `2024-12-28`) apparié.
- [ ] **Étapes 2 à 4 :** échec, implémentation, réussite. **Étape 5 :** commit
  `feat: add trailing twelve months and year-over-year functions` (`Refs #13`).

### Tâche 7 : les 22 lignes et le service

**Consomme :** les trois fonctions. **Produit :** `CellMark(label: str, published_at: date, is_new: bool)` et
`MatrixRow.marks: tuple[CellMark | None, ...] = ()` dans `domain/models.py` ; un fichier `sql/matrix/fund_<key>.sql`
par ligne, qui renvoie `(period_start, value, fiscal_label, published_at, is_new)` ; clés : pour chacune de
`revenue`, `net_income`, `eps_diluted`, `operating_income`, `operating_cash_flow`, `capex`, `free_cash_flow` :
`<k>`, `<k>_yoy`, `<k>_ttm`, plus `operating_margin_ttm`. `is_new` vaut vrai si `published_at` tombe dans la colonne.
Free cash flow = flux d'exploitation − investissements (même fin de période) ; marge = résultat d'exploitation TTM
÷ revenu TTM, en pourcentage. Une ligne dérivée de plusieurs faits porte la date et l'étiquette du plus récent.
Étiquette : `fiscal_label` avec `asset_fiscal_calendar` ; `'T4 2025'`.
`ROWS` reçoit un groupe `FUNDAMENTAL_ROWS` ajouté **seulement si** l'action a au moins une observation d'une des six
métriques ; `_values` accepte les lignes à 5 colonnes et remplit `marks`.

- [ ] **Étape 1 :** `test_matrix_fundamental_rows.py` (données de test à la main) : colonne de fin de mois avant le
  dépôt → valeur du trimestre précédent, `is_new` faux ; colonne contenant le dépôt → nouveau trimestre,
  `is_new` vrai, étiquette `T4 2025` ; **action sans faits (ou ETF) : aucune ligne `fund_*`, pas d'erreur** ; BPA
  d'un trimestre après le 10-K : T3 reporté (`is_new` faux) ; `free_cash_flow` = flux − investissements ;
  `operating_margin_ttm` en pourcentage ; les 8 lignes existantes inchangées (`test_matrix_service.py` passe).
- [ ] **Étapes 2 à 4 :** échec, implémentation, réussite (suite complète). **Étape 5 :** commit
  `feat: add fundamental rows to the matrix` (`Refs #13`).

### Tâche 8 : affichage en ligne de commande

- [ ] **Étape 1 :** dans `tests/test_matrix_cli.py`, une action avec faits : la valeur nouvelle est suivie de `*`
  (les périodes partielles gardent leur `*` d'en-tête), les lignes `fund_*` sont groupées après les 8 existantes, les
  montants en dollars sont affichés en millions (comme le volume), le BPA en dollars.
- [ ] **Étapes 2 à 4 :** échec, implémentation dans `matrix.py` (`SCALES`, marque), réussite. **Étape 5 :** commit
  `feat: show fundamentals in the matrix command` (`Refs #13`).

### Tâche 9 : preuve sur données réelles et mesure

Exécution réelle (réseau, base locale, `.env` non affiché) ; rien ne se commite.

- [ ] **Étape 1 :** `dbmate up` ; `python -m meridian.ingest_edgar NFLX` puis `AAPL` si l'action est suivie, sinon
  `python -m meridian.market add AAPL`. Relancer NFLX : **0 inséré**.
- [ ] **Étape 2 :** `python -m meridian.matrix NFLX --granularity month --periods 12` : colonne de décembre 2025 =
  T3 de 11 510 M$ (non `*`), colonne de janvier 2026 = T4 de 12 051 M$ avec `*` ; BPA T1 2025 à 0,66 $ ; colonne
  antérieure au 2026-01-23 sans le T4. Comparer un trimestre récent au communiqué de résultats publié par l'entreprise.
- [ ] **Étape 3 :** `--granularity day --periods 500` et `--granularity quarter` : relever le temps d'exécution. Aucun
  pré-calcul sauf si une mesure le justifie (consigne du projet) ; noter le temps dans `docs/STATUS.md`.
- [ ] **Étape 4 :** ingérer l'échantillon de 32 sociétés de la spec (tickers un par un, 10 requêtes/s maximum) et
  lister les avertissements « missing » ; ils doivent être ceux de la spec (XOM, PFE, BBW : résultat d'exploitation ;
  JPM ; NVAX : investissements).

### Tâche 10 : documents

- [ ] **Étape 1 :** `docs/DECISIONS.md` : D27 (première publication, comparatifs écartés, split ≠ révision),
  D28 (dérivés à la lecture), D29 (identifiants dans `asset_identifiers`, concepts en constante), avec date et
  statut ; `docs/diagrams/data-model.md` : ER mis à jour ; `README.md` : commande `ingest_edgar` et
  `SEC_USER_AGENT` ; `docs/ROADMAP.md` et `docs/STATUS.md` (fin de livraison 1, prochaine action : livraison 2).
- [ ] **Étape 2 :** commit `docs: record the fundamentals decisions and the delivery` (`Refs #13`).

## Fin

Relecture finale par un sous-agent `fable` sur tout l'écart de la livraison, avec la spec, ce plan et les points de
vigilance ci-dessus ; corrections en une passe, chacune avec un test qui échoue d'abord.
