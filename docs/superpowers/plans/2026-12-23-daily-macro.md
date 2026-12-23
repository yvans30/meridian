# Macro mensuelle en vue quotidienne et hebdomadaire, plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** remplir Taux Fed, Inflation et Chômage en `day` et `week` avec la dernière valeur déjà publiée, marquée (#15).

**Architecture:** une fonction SQL `macro_known(ticker, code, on)` donne chaque mois mesuré dans sa dernière version
publiée au plus tard à `on`. Les 3 fichiers `sql/matrix/` l'appellent par colonne en `day`/`week` et renvoient
`period_start, value, label, published_at, is_new` ; en `month` et plus, le calcul actuel est inchangé et la marque nulle.
`build_matrix` construit les marques de toute ligne qui en renvoie.

**Tech Stack:** PostgreSQL (dbmate), psycopg, pytest.

**Spec:** `docs/superpowers/specs/2026-12-23-daily-macro-design.md`

## Global Constraints

- `main`, commits Conventional Commits sans mention d'IA, `Refs #15`, `Closes #15` au dernier. 120 colonnes remplies.
- Contrat de l'API inchangé (`marks` existe) ; `marks` reste `[]` pour une ligne sans aucune marque.
- `month`, `quarter`, `year` : valeurs identiques à avant (tests existants verts).

## Review Focus

- Révision publiée après la colonne : la colonne garde l'ancienne version.
- Colonne en cours : date d'arrêt = aujourd'hui, pas la fin de la semaine.
- Inflation sans mois de base : vide, pas d'erreur.
- Série absente : ligne vide, avertissement inchangé.

---

### Task 1: `macro_known` et les 3 lignes as-of

**Files:** Create `db/migrations/20261223000001_create_macro_known.sql` ; Modify `backend/src/meridian/sql/matrix/
{fed_funds,inflation,unemployment}.sql`, `backend/src/meridian/timeline/service.py`, `backend/tests/helpers.py`
(`add_vintages(conn, ticker, code, start, end, [(value, "YYYY-MM-DD"), …])`), `backend/tests/test_matrix_macro_rows.py`.

- [ ] Tests (remplacent `test_monthly_rows_are_empty_below_the_month`), avec CPI/chômage/taux Fed publiés à de vraies
  dates : la veille de la publication montre le mois précédent, reporté ; le jour de la publication montre le nouveau
  mois, `is_new` ; une révision publiée après la colonne n'y apparaît pas ; en `week` la colonne en cours s'arrête à
  `today` ; inflation sans base = vide ; `month` : marques nulles, valeurs inchangées ; `build_matrix` en `day` donne
  des marques de label `2025-10` et en `month` `marks == ()`.
- [ ] Rouge, puis implémentation, puis `pytest` complet vert. Commit `feat: show the last published macro values in
  daily and weekly columns`.

### Task 2: Descriptions, documents, preuve réelle

- [ ] Descriptions des 3 lignes : ajout « En vue jour et semaine : dernière valeur déjà publiée à la fin de la colonne. »
  (tests de `test_api.py` adaptés), OpenAPI inchangé.
- [ ] Spec d'agrégation (règle `day`/`week`), D34 dans `DECISIONS.md`, question ouverte « colonnes mensuelles en valeurs
  d'aujourd'hui », `STATUS.md`.
- [ ] Réel : NFLX quotidien, CPI d'octobre visible jusqu'au 2026-12-09, novembre nouveau le 2026-12-10 ; temps en
  quotidien 500 colonnes avant/après. Commit `Closes #15`.
