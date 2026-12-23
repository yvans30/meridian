# Vue annuelle des fondamentaux, plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** en année, lignes 12 mois visibles, couverture écrite dans la cellule en trimestre et année, note (#18).
**Spec:** `docs/superpowers/specs/2026-12-23-yearly-fundamentals-design.md`. Frontend seulement.

Contraintes : `main`, commits sans mention d'IA, `Refs #18` / `Closes #18` ; 120 colonnes ; aucune couleur en dur.

### Task 1: Règles et grille

- [ ] `format.spec.ts` : `isDetail(key, granularity)` — en `year`, `revenue` et `revenue_yoy` sont des détails,
  `revenue_ttm` et `operating_margin_ttm` non ; ailleurs, comportement actuel. `coverage(mark, granularity)` —
  `'T3 2025'` en `quarter`, `'à fin T3 2025'` en `year`, `null` en `month`/`week`/`day` ou sans étiquette.
- [ ] `app.spec.ts` avec `nflx-fundamentals-year.json` (réponse réelle) : 8 lignes de fondamentaux visibles en année dont
  `revenue_ttm`, pas `revenue` ; note annuelle présente ; `[data-coverage]` de `revenue_ttm` colonne 2025 = `à fin T3
  2025` ; dépliée : `revenue` présent avec `pl-8`, `revenue_ttm` sans ; en mois (fixture mensuelle) aucun
  `[data-coverage]`.
- [ ] Rouge, implémentation (`format.ts`, `matrix-grid.ts`), vert, build ; commit `feat: show trailing twelve months in
  the yearly view` ; docs (`STATUS.md`, D36) avec `Closes #18`.
