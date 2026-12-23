# Vue annuelle des fondamentaux

_2026-12-23 · statut : approuvée (autonomie, avis d'un sous-agent spécialiste des données financières) · ticket #18_

## Intention

En année, une colonne montre le dernier trimestre déposé : la colonne 2025 de NFLX affiche 11 510 M$ (T3 2025), qu'on lit
comme le chiffre de l'année. Le cumul sur 12 mois à la fin de l'année (43 379 M$, T4 2024 à T3 2025) est la seule
grandeur de taille « année » connue à la fin de la colonne. Les données ne changent pas : seul l'affichage change.

## Approches (avis du spécialiste)

| Option | Retenue | Raison |
|---|---|---|
| A+ : en année, les lignes 12 mois deviennent les lignes visibles ; période couverte écrite dans la cellule | oui | point-in-time respecté, règle d'écran seulement |
| B : exercice fiscal complet dans la colonne | non | look-ahead (déposé après la fin de la colonne), ou rangé dans l'année suivante |
| C : statu quo, infobulle | non | personne ne survole chaque cellule |

## Règles d'écran

- **Année** : lignes visibles = `*_ttm` (7) et `operating_margin_ttm` ; montants trimestriels et `_yoy` dans Détails.
  Retrait des lignes de détail : ceux qui sont repliés dans cette granularité. Ordre de l'API inchangé.
- **Trimestre et année** : sous la valeur, en petit (`data-coverage`), la période fiscale de la marque : `T3 2025` en
  trimestre, `à fin T3 2025` en année. Jour, semaine, mois : rien (le mois est trop dense, l'infobulle suffit).
- **Note** en année, sous la note de dépôt : « Vue annuelle : cumul des 4 derniers trimestres déposés à la fin de
  l'année affichée, pas l'exercice fiscal ; l'exercice complet apparaît dans la colonne de l'année suivante. »
- L'état Détails reste unique pour toutes les granularités (un état par granularité : rien ne le demande encore).

## Risque

Confondre 12 mois glissants et exercice fiscal : la couverture écrite dans la cellule et la note le disent.

## Vérification

Tests sur une réponse réelle de NFLX en année (3 colonnes) : lignes visibles, note, couverture `à fin T3 2025`, ligne
`revenue` absente repliée et présente dépliée en retrait ; en mois, aucune couverture ; en trimestre, couverture `T3 …`.
