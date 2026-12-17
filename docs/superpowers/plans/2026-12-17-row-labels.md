# Libellés des lignes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** une seule unité par ligne et une définition au survol de chaque libellé, dans la matrice et le panneau.

**Architecture:** `Row` (`timeline/service.py`) porte libellé sans unité et `description` ; les modèles de domaine et le contrat OpenAPI les exposent ; l'écran affiche l'unité depuis `unit` et la définition en `title`.

**Tech Stack:** Python 3.12, FastAPI, Pydantic 2, Angular 22, openapi-typescript.

**Spec:** `docs/superpowers/specs/2026-12-17-row-labels-design.md` (le tableau des définitions y est la source).

## Global Constraints

- Les définitions et libellés sont ceux du tableau de la spec, mot pour mot ; descriptifs uniquement, aucun conseil.
- Contrat : après un changement de forme, régénérer `docs/api/openapi.json`
  (`cd backend && .venv/bin/python -m meridian.api --openapi > ../docs/api/openapi.json`) puis
  `cd frontend && npm run types` ; `npm test` échoue si `schema.d.ts` est périmé.
- Tests backend : `cd backend && .venv/bin/pytest` (Docker) ; frontend : `npm test`. `ruff check .` propre.
- Style : commentaires rares, 120 colonnes. Messages de commit courts, à l'impératif, **sans aucune mention d'IA**.

## Review Focus

- Aucun libellé de l'API ne contient `%`, `(` ni `points` (tâche 1).
- Chaque ligne, matrice et résumé, a une `description` non vide (tâche 1).
- La commande `python -m meridian.matrix` montre toujours l'unité des lignes en pourcentage (tâche 1).
- Une valeur absente reste `—` et l'unité ne s'affiche pas seule dans le panneau (tâche 2).

---

### Task 1: API et commande `matrix`

**Files:**
- Modify: `backend/src/meridian/timeline/service.py` (`Row`, `ROWS`, `build_matrix`), `timeline/summary.py` (`_change`),
  `backend/src/meridian/domain/models.py` (`MatrixRow`, `MacroChange`), `backend/src/meridian/api/schemas.py`
  (`RowOut`, `MacroOut`), `backend/src/meridian/matrix.py` (`render`)
- Test: `backend/tests/test_api.py`, `backend/tests/test_matrix_service.py`, `backend/tests/test_matrix_cli.py`

**Interfaces:**
- Produces: `Row.description: str` ; `MatrixRow.description: str` et `MacroChange.description: str` (champs
  obligatoires : les trois constructions de `MatrixRow` de `test_matrix_cli.py` sont mises à jour) ;
  `RowOut.description: str` et `MacroOut.description: str`. Libellés : `Clôture ajustée`, `Rendement`,
  `Écart au S&P 500`, `Volume ajusté`, `Taux Fed`, `Taux 10 ans`, `Inflation sur un an`, `Chômage`.

- [ ] **Step 1: Write the failing tests**

```python
def test_labels_carry_no_unit_and_every_row_is_described():
    for row in ROWS:
        assert not any(mark in row.label for mark in ("%", "(", "points"))
        assert len(row.description) > 20


def test_the_spread_is_described_against_spy():
    assert "SPY" in next(row for row in ROWS if row.key == "spread").description
```

  Dans `test_api.py`, les listes de `rows` et de `macro` des deux tests contiennent les nouveaux libellés et la
  `description` attendue (copiée de la spec) dans chaque dictionnaire de ligne. Dans `test_matrix_cli.py` :
  `render` affiche `Rendement %` et `Écart au S&P 500 pts` pour des lignes d'unité `percent` et `points`, et
  `Clôture ajustée` sans unité.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_api.py tests/test_matrix_service.py tests/test_matrix_cli.py -v`.
  Expected: FAIL.
- [ ] **Step 3: Implement** : champ `description` sur `Row` et les huit entrées de `ROWS` (textes de la spec) ;
  `build_matrix` et `_change` le transmettent ; `render` ajoute ` %` ou ` pts` au libellé pour les unités `percent` et
  `points` seulement.
- [ ] **Step 4: Régénérer le contrat** (commande des contraintes), puis `cd frontend && npm run types`.
- [ ] **Step 5: Run** `.venv/bin/pytest -q && .venv/bin/ruff check .`. Expected: PASS.
- [ ] **Step 6: Commit** `git commit -m "feat: describe each row and drop units from labels"`

### Task 2: Écran

**Files:**
- Modify: `frontend/src/app/matrix-grid.ts`, `frontend/src/app/period-panel.ts`,
  `frontend/src/testing/nflx-month.json`, `frontend/src/testing/nflx-summary.json`
- Test: `frontend/src/app/app.spec.ts`

**Interfaces:**
- Consumes: `description` des types générés (tâche 1).
- Produces: libellé de ligne de la grille et libellé macro du panneau avec `title` = `description` ; le panneau
  affiche l'unité (`unitLabel(row.unit)`) à côté du libellé macro, comme la grille.

- [ ] **Step 1: Mettre à jour les fixtures** : libellés sans unité et `description` de la spec dans les deux JSON.
- [ ] **Step 2: Write the failing tests** dans `app.spec.ts` (texte normalisé : espaces fusionnés, `trim()`)
  - `it('shows each unit once in the grid')` : la ligne `fed_funds` se lit `Taux Fed %`, la ligne `spread`
    `Écart au S&P 500 pts`, la ligne `close` `Clôture ajustée $`.
  - `it('describes each grid row on hover')` : le `title` du libellé `spread` contient `SPY`.
  - `it('shows each unit once in the panel and describes the rows')` : après un glissé, le libellé macro
    `fed_funds` se lit `Taux Fed %` et son `title` est sa description ; une valeur absente reste `—`.
- [ ] **Step 3: Run** `npm test`. Expected: FAIL.
- [ ] **Step 4: Implement** le `title` sur les deux libellés et l'unité dans le panneau.
- [ ] **Step 5: Run** `npm test && npm run build`. Expected: PASS.
- [ ] **Step 6: Documenter** : `docs/DECISIONS.md` (D29, définitions dans l'API), `docs/STATUS.md`.
- [ ] **Step 7: Commit** `git commit -m "feat: show each unit once and describe rows on hover"`
