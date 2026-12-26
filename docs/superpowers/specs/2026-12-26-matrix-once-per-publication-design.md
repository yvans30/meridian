# Vue jour : un calcul par publication plutôt que par colonne (#25)

_2026-12-26 · spec courte · choisie avec l'utilisateur (approche A)_

## Besoin et mesure

La vue jour de NFLX sur 500 colonnes met environ 8 s ; la vue mois sur 12 colonnes, 0,35 s. Mesure à chaud :

| Poste | Temps |
|---|---|
| SQL (39 requêtes) | 8,00 s |
| Assemblage Python | 0,07 s |
| dont 22 lignes de fondamentaux | ~4,7 s (0,09 s par TTM, 0,22 à 0,44 s par trimestre ou variation sur un an) |
| dont inflation, chômage, taux Fed | 1,82 s, 0,74 s, 0,40 s |
| dont US10Y | 0,27 s |

Cause : chaque requête rappelle, pour chaque colonne, une fonction (`fund_quarters`, `fund_ttm`, `fund_yoy`,
`macro_latest_known`, `macro_known`) avec la date de fin de la colonne. Ces fonctions ne dépendent de cette date que
par le filtre des versions publiées (`published_at::date <= p_as_of`). Leur résultat ne change donc qu'à une
publication : 8 publications du chiffre d'affaires en deux ans pour 500 colonnes.

## Approches considérées

- **A. Un calcul par publication (retenue).** Pour chaque colonne, on détermine la dernière date de publication
  connue à sa fin ; on calcule la fonction une fois par date distincte ; chaque colonne reprend le résultat de sa
  date. Calcul à la volée conservé (D-agrégation SQL), aucun état à invalider, `as_of` inchangé. Essai sur
  `fund_revenue` : 0,234 s → 0,061 s, résultats identiques ligne à ligne.
- **B. Table matérialisée des valeurs TTM et sur un an.** Lecture instantanée, mais donnée dérivée qui peut diverger
  de sa source à chaque révision, et qu'il faudrait stocker telle que connue à chaque date (bitemporel). Écartée.
- **C. Cache de la réponse JSON.** Ne corrige ni le premier appel ni les nouvelles dates `as_of`, ajoute un service
  et une invalidation ; contraire à « pas de cache sans mesure qui le justifie ». Envisageable plus tard si une
  mesure le demande encore.

## Conception

```mermaid
flowchart LR
  P[matrix_periods : 500 colonnes] --> K["known : dernière publication ≤ fin de colonne"]
  K --> D["dates distinctes (~8)"]
  D --> F["fund_ttm / fund_quarters / fund_yoy / macro_* : 1 appel par date"]
  F --> J["jointure colonne ↔ date"]
  P --> J
```

- Deux fonctions SQL (migration) donnent la date de connaissance utile :
  `fund_known_on(p_asset_id int, p_codes text[], p_on date) returns date` et
  `macro_known_on(p_ticker text, p_code text, p_on date) returns date` : la plus grande date de publication
  (`(published_at at time zone 'UTC')::date`, la même expression que `fund_facts`) inférieure ou égale à `p_on`.
  Une ligne à deux métriques (marge, cash-flow libre) passe les deux codes.
- Forme commune des requêtes de fondamentaux :

  ```sql
  with p as (
    select p.*, fund_known_on(%(asset_id)s, array['REVENUE'], least(p.period_end, %(today)s)) as known
    from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s) p
  ), f as (
    select k.known, t.* from (select distinct known from p where known is not null) k
    cross join lateral (<corps actuel, avec k.known à la place de least(p.period_end, today)>) t
  )
  select p.period_start, f.value, fiscal_label(...), f.published_at, f.published_at between ... as is_new
  from p left join asset_fiscal_calendar c on c.asset_id = %(asset_id)s left join f on f.known = p.known
  order by p.period_start;
  ```

- Macro mensuelle (inflation, chômage, taux Fed) : seules les branches qui appellent `macro_latest_known` et
  `macro_known` passent à cette forme ; la branche mois/trimestre/année, qui lit déjà la série une fois, ne change pas.
- `is_new` et les étiquettes restent calculés par colonne : seul le résultat de la fonction est partagé.

## Hors périmètre

US10Y (série quotidienne, 0,27 s), `known_values` calculé sur toute la base, un cache, une table matérialisée.
On remesure après ce chantier et on décide ensemble de la suite.

## Vérification

- Toute la suite existante passe sans changer un attendu.
- Nouveau test : pour chaque ligne de fondamentaux et de macro, la vue jour d'une plage contenant plusieurs
  publications donne, colonne par colonne, la même valeur, la même étiquette et le même `is_new` qu'une vue d'une seule
  colonne arrêtée à ce jour (`periods=1&until=jour`), ce qui exclut toute erreur de jointure entre colonnes.
- Script de mesure versionné (`backend/scripts/profile_matrix.py`) : temps par fichier SQL et total ; cible pour la
  vue jour NFLX sur 500 colonnes : moins de 1 s de SQL hors US10Y.
