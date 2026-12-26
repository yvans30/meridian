# Vue jour : un calcul par publication — plan

> Spec : `docs/superpowers/specs/2026-12-26-matrix-once-per-publication-design.md` · ticket #25 · exécution en ligne.

## Contraintes

- Aucun attendu de test existant ne change. Lignes de 120 colonnes au plus, commentaires rares.
- Même expression de date que la fonction remplacée : `(published_at at time zone 'UTC')::date` pour les
  fondamentaux (`fund_facts`), `published_at::date` pour la macro (`macro_known`).

## Tâche 1 — Test de cohérence (rouge attendu : aucun ; il fixe le comportement avant la réécriture)

- `backend/tests/test_matrix_once_per_publication.py` : séances quotidiennes ajoutées à ZZA autour des publications
  (07-24, 07-25, 11-04, 11-05, 11-06, 12-01, 12-02) et une révision ; pour chaque ligne fund_* et macro mensuelle,
  `build_matrix(day, N)` égale colonne par colonne `build_matrix(day, 1, until=jour)` (valeur et marque), pour
  `today` = 2025-12-16 et 2025-11-05.
- `fund_known_on` / `macro_known_on` : test direct (null avant la première publication, date exacte le jour même,
  plus grande des deux métriques).

## Tâche 2 — Migration `20261226000001_create_known_on.sql`

- `fund_known_on(p_asset_id int, p_codes text[], p_on date) returns date`.
- `macro_known_on(p_ticker text, p_code text, p_on date) returns date`.

## Tâche 3 — Réécriture des 22 fichiers `fund_*.sql` (forme de la spec), puis inflation, chômage, taux Fed

- Transformation mécanique des fund_* : la date de colonne `least(p.period_end, %(today)s)` devient `k.known`.
- Macro : seules les branches jour/semaine passent par `known` ; `known` vaut null hors jour/semaine.

## Tâche 4 — Mesure et documentation

- `backend/scripts/profile_matrix.py <ticker> <granularity> <count>` : temps par fichier SQL, total.
- Mesure avant/après dans STATUS ; décision D42 ; `Closes #25`.
