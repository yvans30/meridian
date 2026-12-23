# Macro mensuelle en vue quotidienne et hebdomadaire

_2026-12-23 · statut : approuvée · ticket #15 · révise une règle de `2026-12-16-aggregation-engine-design.md`_

## Intention

Comprendre une tendance, c'est voir ce que le marché savait le jour où le prix a bougé. En vue `day` et `week`, les
lignes Taux Fed, Inflation sur un an et Chômage sont vides (0 cellule sur 60 pour NFLX). Elles montreront la dernière
valeur **déjà publiée** à la fin de la colonne, marquée comme les fondamentaux (nouvelle le jour de la publication,
reportée ensuite). Choix de l'utilisateur : la date de publication, pas le niveau du mois.

## Objectifs

- Une colonne jour ou semaine donne, pour les 3 lignes, la valeur la plus récente (par mois mesuré) dont une version a
  été publiée au plus tard à la fin de la colonne, dans sa version la plus récente publiée à cette date.
- La cellule porte une marque : mois mesuré (`2026-10`), date de publication, `is_new` si publiée dans la colonne.
- Les granularités `month` à `year` ne changent pas.

## Hors périmètre

Vue as-of des colonnes mensuelles et plus (elles montrent les valeurs connues aujourd'hui, ce qui reste incohérent avec
la vue jour : chantier à part), nouvelles séries macro, `us10y` (déjà quotidien), lisibilité de l'écran (ticket suivant).

## Ce que la donnée permet (vérifié le 2026-12-23)

Les dates de publication des 3 séries viennent d'ALFRED et sont réelles, avec révisions (jusqu'à 5 versions) : le CPI de
novembre 2026 est publié le 2026-12-10, le chômage le 2026-12-04, le taux Fed le 2026-12-01. L'as-of par publication est
donc possible sans nouvelle ingestion. Limite connue : `FredProvider` date à 00:00 UTC, donc une valeur compte comme
connue dès le début du jour de sa publication.

Un « — » restera pour : un mois sans valeur publiée avant la colonne, et l'inflation quand le mois de base un an plus tôt
manque (octobre 2025 est absent de la base, d'où l'inflation d'octobre 2026 vide en mensuel).

## Approches

| Approche | Retenue | Raison |
|---|---|---|
| **SQL as-of sur `observation_vintages`**, dans les 3 fichiers `sql/matrix/` (jointure latérale par colonne) | oui | même mécanique que les fondamentaux (D31), pas de nouveau composant |
| Calcul en Python dans `build_matrix` | non | disperse la règle hors du SQL (D9) |
| Pré-calcul des valeurs par jour | non | rien ne le justifie sans mesure |

## Règles

- **Date d'arrêt** de la colonne : `least(period_end, today)`. Une valeur est connue si `published_at::date <= arrêt`.
- **Valeur** : parmi les observations connues, celle au `period_end` le plus récent ; version : la plus récente connue.
- **Inflation** : `(dernier / même mois un an avant − 1) × 100`, les deux lus à la même date d'arrêt ; manque de base = vide.
- **Marque** : `label` = mois mesuré `YYYY-MM`, `published_at` = date de publication de la version affichée,
  `is_new` = publiée dans [début, fin] de la colonne. Mêmes champs que `CellMarkOut`, aucun changement de contrat.
- **Description des lignes** : ajoute « en vue jour et semaine : dernière valeur déjà publiée à la fin de la colonne ».

## Écran

Aucun code d'écran : les cellules à marque reçoivent déjà gras et trait (nouvelle), gris (reportée) et l'infobulle
`2026-10 · publié le 2026-11-10 (il y a N jours)`. Seules les définitions changent, avec l'API.

## Vérification

- SQL, avec de vraies dates de publication (le helper `add_values` en date de fausses, janvier 2026) : colonne la veille
  de la publication = mois précédent, reportée ; colonne du jour = nouvelle ; une révision publiée plus tard ne change
  pas une colonne antérieure ; semaine ; un mois sans base pour l'inflation ; `month`, `quarter` et `year` inchangés.
- Remplace le test « vides en day et week ».
- Réel : NFLX en quotidien, 3 lignes remplies, valeur du 2026-11-10 = octobre et non novembre, nouvelle le 2026-12-10
  pour le CPI de novembre.
- Temps de réponse en quotidien (500 colonnes) mesuré avant et après, sans optimiser.

## À ne pas oublier

- Corriger la phrase de la spec d'agrégation (« on ne répète pas une valeur mensuelle ») et consigner la décision.
- Les colonnes `month` et plus continuent de montrer les valeurs révisées d'aujourd'hui : à noter dans les questions
  ouvertes.
