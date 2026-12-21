# Fondamentaux US, livraison 2 : API et écran, plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** exposer les 22 lignes de fondamentaux et leurs marques dans `GET /assets/{ticker}/matrix`, et les afficher dans
un groupe « FONDAMENTAUX » de la grille (ticket #13).

**Architecture:** le domaine porte déjà `MatrixRow.marks` et `build_matrix(..., with_fundamentals=True)` ; l'API les
branche (nouvelle unité `usd_total`, champ `marks`). Côté écran, un `FundamentalsService` (état replié/déplié en
`localStorage`) et `MatrixGrid` affichent groupe, bouton, note, cellules nouvelles/reportées et infobulle. L'écran ne
calcule aucun chiffre financier.

**Tech Stack:** FastAPI + pydantic + pytest (`backend/`), Angular 22 + Tailwind v4 + Vitest (`frontend/`).

**Spec:** `docs/superpowers/specs/2026-12-21-fundamentals-screen-design.md`

## Global Constraints

- Travail sur `main`, sans branche ni worktree. Commits Conventional Commits, `Refs #13` en pied, `Closes #13` sur le
  dernier. Aucune mention d'IA, aucun `Co-Authored-By`, aucun lien de session dans les messages.
- Lignes de 120 colonnes remplies, commentaires rares et courts. Code, noms et commits en anglais ; libellés d'écran en
  français.
- Aucune couleur en dur dans les composants : variables de thème (`frontend/src/styles/theme.css`).
- `schema.d.ts` est généré (`npm run types` depuis `frontend/`) : ne jamais l'éditer à la main. `docs/api/openapi.json`
  se régénère avec `python -m meridian.api --openapi > ../docs/api/openapi.json` depuis `backend/`.
- Tests : `pytest` depuis `backend/`, `npm test` depuis `frontend/` (lance aussi `types:check`).
- `GET /assets/{ticker}/summary` ne change pas. Pas de teinte de chaleur sur les lignes de fondamentaux.
- Les 7 lignes visibles : `revenue`, `net_income`, `eps_diluted`, `operating_income`, `operating_cash_flow`, `capex`,
  `free_cash_flow`. Détails : les `_yoy`, `_ttm` et `operating_margin_ttm`.
- Clé `localStorage` : `meridian-fundamentals-details`. Jeton de thème : `--new-mark`. Attribut du bouton :
  `data-details-toggle`.
- Données NFLX : réelles seulement pour la fixture enregistrée de la tâche 3 ; jamais d'invention de chiffres.

## Review Focus

- ETF ou action sans faits : 8 lignes, `marks` vide, aucune erreur (le groupe est absent de l'écran, sans message).
- Cellule vide dans une ligne de fondamentaux : `marks[i]` vaut `null`, affichage `—`, ni gras ni gris.
- `localStorage` bloqué ou valeur illisible : replié par défaut, le bouton marche quand même.
- Colonnes inversées : `marks` s'inverse avec `values`, le gras reste sur la bonne colonne.
- Étiquette fiscale nulle : l'infobulle omet la période ; colonne en cours : l'âge se compte jusqu'à aujourd'hui.
- Réponse sans `marks` (anciennes lignes, liste vide) : la grille ne plante pas.

---

### Task 1: API — `usd_total` et `marks`

**Files:**
- Modify: `backend/src/meridian/api/schemas.py`, `backend/src/meridian/api/app.py`,
  `backend/src/meridian/timeline/service.py`, `backend/tests/test_api.py`,
  `backend/tests/test_matrix_fundamental_rows.py` (unités attendues), `docs/api/openapi.json`,
  `frontend/src/app/api/schema.d.ts` (régénéré), `frontend/src/app/api/types.ts`

**Interfaces:**
- Produces: `Unit` = `Literal["usd", "usd_total", "percent", "points", "shares"]` ;
  `class CellMarkOut(BaseModel): label: str | None; published_at: date; is_new: bool` ;
  `RowOut.marks: list[CellMarkOut | None] = []` ; type TS `CellMarkOut` exporté de `api/types.ts`.
  Unité `usd_total` pour `revenue`, `net_income`, `operating_income`, `operating_cash_flow`, `capex`,
  `free_cash_flow` et leurs `_ttm` ; `eps_diluted` et `eps_diluted_ttm` restent `usd`.

- [ ] **Step 1: Write the failing tests** in `test_api.py`, avec un fixture de faits calqué sur `facts` de
  `test_matrix_fundamental_rows.py` (le mettre dans `conftest.py` ou `helpers.py` s'il doit être partagé) :
  `test_a_stock_with_facts_returns_22_fundamental_rows_with_marks` (30 lignes au total = 8 + 22 ; pour chaque ligne de
  fondamentaux, `len(marks) == len(values)` ; unités de `revenue`/`revenue_ttm`/`capex_ttm` = `usd_total`,
  `eps_diluted` = `usd`, `revenue_yoy` et `operating_margin_ttm` = `percent` ; une marque vaut
  `{"label": "T4 2025", "published_at": "2025-11-05", "is_new": True}`) ;
  `test_a_stock_without_facts_keeps_the_eight_rows_and_empty_marks` (8 lignes, `marks == []` partout) ;
  `test_an_empty_fundamental_cell_has_a_null_mark`. Adapter `test_the_matrix_comes_by_rows_with_numbers` pour le champ
  `"marks": []` des 8 lignes.
- [ ] **Step 2: Run** `cd backend && pytest tests/test_api.py tests/test_matrix_fundamental_rows.py -v`. Expected: FAIL
  (`marks` absent, route sans fondamentaux, unité `usd`).
- [ ] **Step 3: Implement** `CellMarkOut`, `RowOut.marks` et `Unit` dans `schemas.py` ; dans `service.py`, donner à
  `FUNDAMENTALS` une unité par montant (`usd_total`, `usd` pour `eps_diluted`) utilisée pour `""` et `_ttm` ; dans
  `app.py`, la route appelle `build_matrix(conn, ticker, granularity, periods, until, today, with_fundamentals=True)`.
  `model_dump` convertit déjà `Decimal` et `CellMark` ; vérifier que `values` reste en `float`.
- [ ] **Step 4: Run** `pytest` complet depuis `backend/`. Expected: tout passe (corriger les tests de lignes existants
  qui attendent `usd` pour un montant).
- [ ] **Step 5: Regenerate the contract.** Depuis `backend/` : `python -m meridian.api --openapi > ../docs/api/openapi.json`
  ; depuis `frontend/` : `npm run types`, puis ajouter `export type CellMarkOut = components['schemas']['CellMarkOut'];`
  à `types.ts`. Run `npm run types:check`. Expected: exit 0.
- [ ] **Step 6: Commit** `feat: expose fundamental rows and cell marks in the matrix API` (+ `Refs #13`).

---

### Task 2: Formats, groupe et état replié

**Files:**
- Create: `frontend/src/app/fundamentals.service.ts`, `frontend/src/app/fundamentals.service.spec.ts`
- Modify: `frontend/src/app/format.ts`, `frontend/src/app/format.spec.ts`, `frontend/src/styles/theme.css`,
  `frontend/src/styles.css`, `frontend/src/app/theme-contrast.spec.ts`

**Interfaces:**
- Consumes: `Unit` `usd_total` (tâche 1).
- Produces: `Group` gagne `'FONDAMENTAUX'` (entre `'MARCHÉ'` et `'MACRO · US'`) ; `groupOf(key)` renvoie
  `'FONDAMENTAUX'` pour les 22 clés ; `isDetail(key: string): boolean` (vrai pour `_yoy`, `_ttm`, `operating_margin_ttm`) ;
  `formatValue` gère `usd_total` (millions, entier, espace insécable fine U+202F en séparateur de milliers) et `_yoy`
  signé ; `unitLabel('usd_total')` = `'M$'` ; `FundamentalsService { readonly details: Signal<boolean>; toggle(): void }` ;
  variable `--new-mark` et couleur Tailwind `new-mark`.

- [ ] **Step 1: Write the failing tests.**
  `format.spec.ts` : `formatValue('revenue', 'usd_total', 11_510_310_000)` → `'11 510'` (U+202F) ;
  `formatValue('revenue', 'usd_total', -2_500_000)` → `'−3'` ; `formatValue('revenue_yoy', 'percent', 17.61)` →
  `'+17.61'` ; `formatValue('revenue_yoy', 'percent', -3.2)` → `'−3.20'` ; `formatValue('operating_margin_ttm',
  'percent', 20.5)` → `'20.50'` ; `null` → `'—'` ; `groupOf('capex_ttm')` → `'FONDAMENTAUX'` ;
  `isDetail('revenue_ttm')`, `isDetail('operating_margin_ttm')` vrais, `isDetail('revenue')` faux.
  `fundamentals.service.spec.ts`, sur le modèle de `order.service.spec.ts` : replié par défaut ; `toggle` enregistre
  `'open'`/`'closed'` sous `meridian-fundamentals-details` ; relit la valeur stockée ; ignore une valeur invalide ;
  fonctionne quand `localStorage` lève.
  `theme-contrast.spec.ts` : nouveau test `keeps the new-value mark visible against the cell background` — pour les deux
  thèmes, contraste de `new-mark` sur `surface` ≥ 3 ; aussi `['muted', 'surface']` déjà couvert (texte atténué).
- [ ] **Step 2: Run** `npm test` depuis `frontend/`. Expected: FAIL (fonctions et service absents, `--new-mark`
  indéfini, test « same tokens » encore vert).
- [ ] **Step 3: Implement** dans `format.ts` (table `GROUPS` complétée par une liste des clés de fondamentaux dérivée des
  7 + suffixes ; `SIGNED` gagne les clés `_yoy`) ; `FundamentalsService` calqué sur `OrderService` (signal booléen, mêmes
  gardes `try/catch`) ; `--new-mark` dans les deux blocs de `theme.css` (neutre : ni `--selection`, ni les teintes
  hausse/baisse ; gris-bleu clair en sombre, gris-bleu foncé en clair, réglé jusqu'à ce que le test passe) et
  `--color-new-mark` dans `@theme inline`.
- [ ] **Step 4: Run** `npm test`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: format fundamentals and remember the details toggle` (+ `Refs #13`).

---

### Task 3: Groupe FONDAMENTAUX dans la grille

**Files:**
- Create: `frontend/src/testing/nflx-fundamentals-month.json` (réponse réelle enregistrée)
- Modify: `frontend/src/app/matrix-grid.ts`, `frontend/src/app/app.spec.ts`

**Interfaces:**
- Consumes: `FundamentalsService`, `isDetail`, `groupOf`, `CellMarkOut` (tâches 1 et 2).
- Produces: dans le DOM, `tr[data-group]` « FONDAMENTAUX », `button[data-details-toggle]` (`aria-expanded`), note
  `[data-fundamentals-note]`, cellules `td[data-new]` (nouvelle) et `td[data-carried]` (reportée), infobulle `title`.

- [ ] **Step 1: Record the real fixture.** Lancer la base et l'API comme dans le `README.md`, puis depuis la racine :
  `curl -s "localhost:8000/assets/NFLX/matrix?granularity=month&periods=12" > frontend/src/testing/nflx-fundamentals-month.json`
  (adapter le port ; ne pas afficher `.env`). Vérifier : 30 lignes, `marks` de même longueur que `values`, et au moins une
  marque `is_new` vraie. Si la base ou l'API ne sont pas disponibles, **s'arrêter et le dire** : ne pas fabriquer de
  fixture.
- [ ] **Step 2: Write the failing tests** dans `app.spec.ts`, avec la fixture NFLX fondamentaux (et `vi.useFakeTimers` +
  `vi.setSystemTime` pour figer l'horloge) :
  - groupe `FONDAMENTAUX` entre `MARCHÉ` et `MACRO · US` ; replié : 7 lignes de fondamentaux (+ 8 anciennes = 15) ;
    déplié : 30 lignes, `revenue_yoy` et `revenue_ttm` juste après `revenue`, `operating_margin_ttm` en dernier du
    groupe ;
  - le bouton alterne `aria-expanded` `false`/`true` ; l'état survit à une recréation de l'application
    (`localStorage`) ;
  - la note « Dates de dépôt auprès de la SEC ; le communiqué de résultats précède en général de 1 à 3 jours. » est
    présente quand le groupe l'est ;
  - la cellule `revenue` d'octobre 2025 affiche `11 510` en gras avec `data-new`, celle de novembre porte
    `data-carried` et la classe `text-muted`, celle de janvier 2026 affiche `12 051` avec `data-new` ; BPA reporté en
    gris après le 10-K ;
  - infobulle de la cellule de février 2026 (horloge figée) : `T4 2025 · publié le 2026-01-23 (il y a 36 jours)` ;
    colonne en cours : l'âge va jusqu'à aujourd'hui ; `label` nul : `publié le … (il y a N jours)` sans période ;
  - ordre inversé (`OrderService.toggle`) : le gras suit la colonne, `marks` inversé avec `values` ;
  - cellule vide : `—`, sans `data-new` ni `data-carried` ;
  - une réponse sans fondamentaux (`nflx-month.json` existant) : aucun groupe FONDAMENTAUX, aucun bouton, aucune note ;
  - contraste mesuré : `text-muted` sur `surface` ≥ 4,5 dans les deux thèmes (déjà dans `PAIRS` ; le citer en
    commentaire du test n'est pas nécessaire).
- [ ] **Step 3: Run** `npm test`. Expected: FAIL (groupe, bouton, note absents).
- [ ] **Step 4: Implement** dans `matrix-grid.ts` : `GROUP_ORDER` complété ; `groups()` filtre les lignes `isDetail`
  quand `FundamentalsService.details()` est faux ; l'en-tête du groupe FONDAMENTAUX contient le bouton « Détails ▸/▾ »
  et, dans une ligne sous l'en-tête, la note ; l'inversion de `view()` inverse aussi `marks` (si non vide) ; chaque
  cellule de fondamental reçoit `data-new`/`data-carried`, `font-bold` + trait gauche `border-l-2 border-new-mark` pour
  une valeur nouvelle, `text-muted` pour une reportée, et `title` = `${label} · publié le ${published_at} (il y a ${n}
  jours)` avec `n` = jours entiers entre `published_at` et `partial ? aujourd'hui : period.end`. Extraire le texte de
  l'infobulle dans une fonction pure de `format.ts` (`markTitle(mark, until: string): string`) testée à part dans
  `format.spec.ts`.
- [ ] **Step 5: Run** `npm test` puis `npx ng build`. Expected: tout passe, build sans erreur.
- [ ] **Step 6: Commit** `feat: show fundamentals with new and carried marks in the grid` (+ `Refs #13`).

---

### Task 4: Preuve réelle et documents

**Files:**
- Modify: `docs/STATUS.md`, `docs/DECISIONS.md`, `docs/diagrams/` (diagramme d'architecture si une pièce a changé),
  `README.md` si le lancement change

- [ ] **Step 1: Compare with the CLI.** API et proxy lancés : pour NFLX en mensuel, comparer les valeurs de
  `localhost:4200/api/assets/NFLX/matrix?granularity=month` à la sortie de `python -m meridian.matrix NFLX`
  (22 lignes, 12 colonnes). Expected: aucun écart ; noter le résultat, écarts compris, tel quel. Mesurer aussi le temps
  de la réponse mensuelle (la mesure de la livraison 1 : 0,9 s) et le consigner sans optimiser.
- [ ] **Step 2: Update the docs.** `docs/DECISIONS.md` : `usd_total`, `marks` parallèle à `values`, 7 lignes visibles
  contre 15 repliées, avec leurs raisons (tableau « Approches retenues » de la spec). `docs/STATUS.md` : livraison 2
  faite, preuve du jour, rendu non regardé par l'assistant (extension Chrome non connectée) donc à vérifier à l'œil,
  prochaine action = téléphone (#11), langues (#12), remarques de relecture (#7). Mettre le diagramme de la spec à jour
  dans `docs/diagrams/` s'il en existe un pour l'API.
- [ ] **Step 3: Run** `pytest` (backend) et `npm test` (frontend). Expected: tout passe.
- [ ] **Step 4: Commit** `docs: record the fundamentals screen delivery` (+ `Closes #13`).
