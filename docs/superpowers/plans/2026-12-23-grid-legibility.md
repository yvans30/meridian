# Écran matrice : lisibilité, plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Goal:** légende, absent distinct du reporté, en-tête collant, détails en retrait, état lisible au lecteur d'écran,
définitions en langage courant (#16). **Spec:** `docs/superpowers/specs/2026-12-23-grid-legibility-design.md`.

Contraintes : `main`, commits sans mention d'IA, `Refs #16`, `Closes #16` au dernier ; 120 colonnes ; aucune couleur en
dur ; chiffres inchangés.

### Task 1: Définitions (backend)

- [ ] Test `test_descriptions_explain_without_repeating_the_label` (aucune description ne contient « connu à la fin de la
  période », chacune est plus longue que son libellé + 40 caractères, aucune ne contient « bon », « mauvais »,
  « élevé ») ; adapter `DESCRIPTIONS` de `test_api.py`. Rouge, réécriture dans `timeline/service.py`, vert, OpenAPI
  inchangé (les descriptions sont des données). Commit `feat: explain each row in plain words`.

### Task 2: Grille (frontend)

- [ ] Tests `app.spec.ts` : légende `[data-legend]` au texte exact avec fondamentaux, absente avec `nflx-month.json`
  (aucune marque) ; cellule `null` a la classe `text-faint` ; `thead th` a la classe `sticky` ; `tr[data-row=revenue_ttm]
  th` a `pl-8`, `revenue` non ; cellule nouvelle contient `.sr-only` « nouvelle valeur », reportée « valeur reportée ».
  `theme-contrast.spec.ts` : `faint` ≥ 3 sur `surface`. Rouge, implémentation (`--faint` dans les deux thèmes et
  `@theme`), vert, `ng build`. Commit `feat: make the grid legible`, puis docs (`STATUS.md`) avec `Closes #16`.
