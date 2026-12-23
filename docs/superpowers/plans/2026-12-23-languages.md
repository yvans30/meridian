# Français et anglais, plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans.

**Spec:** `docs/superpowers/specs/2026-12-23-languages-design.md`. `main`, commits sans mention d'IA, `Refs #12` /
`Closes #12`, 120 colonnes.

### Task 1: Backend
- [ ] Tests `test_api.py` : `Accept-Language: en` → libellés/définitions anglais (`close` = « Adjusted close »), marque
  `Q4 2025` ; défaut français ; en-têtes `Content-Language`, `Vary` ; avertissement `series_stale` avec `{series, last}`
  et `message` ; erreurs `asset_untracked`, `range_reversed`, `invalid_parameter`, `database_unavailable`,
  `internal_error` avec `code`. Domaine : `Notice(code, params)` avec `message` anglais, `Matrix.warnings` et
  `Summary.warnings` en `Notice` ; `NoPrices(code, params)`. CLI affiche `message`.
- [ ] Rouge, implémentation (`timeline/texts.py` : textes fr/en des lignes ; `build_matrix(..., lang)`,
  `build_summary(..., lang)`), vert, OpenAPI et types régénérés. Commit.

### Task 2: Écran
- [ ] Tests : parité fr/en ; `I18nService` (langue initiale, bascule, stockage bloqué) ; en anglais, aucune chaîne du
  dictionnaire français dans la page (grille, panneau, avertissement, erreur) ; nombres `1,234.5` / `1 234,5` ; la
  bascule redemande la matrice avec `Accept-Language: en`.
- [ ] Rouge, implémentation (`i18n.ts` dictionnaires, `i18n.service.ts`, intercepteur, sélecteur dans la barre,
  `format.ts` paramétré par la langue, groupes à identifiants), vert, build. Commit, docs (D37, D27 précisée, STATUS)
  avec `Closes #12`.
