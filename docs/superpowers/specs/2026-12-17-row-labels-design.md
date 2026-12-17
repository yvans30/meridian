# Libellés des lignes (design court)

## Intention

L'écran affiche `Taux Fed % %` et `Écart au S&P 500 (points) pts` : l'API met déjà l'unité dans le libellé et l'écran
en ajoute une seconde. Certaines lignes sont aussi peu claires pour qui n'a pas de culture financière.

## Objectifs

- Une seule unité par ligne, affichée à côté du libellé à partir du champ `unit`.
- Une courte définition descriptive de chaque ligne, visible au survol du libellé.

## Hors périmètre

- Renommer les lignes (l'utilisateur garde les noms actuels, unité retirée).
- Tout conseil ou interprétation : les définitions disent comment la valeur est calculée, rien de plus.

## Approches

| | Approche | Compromis |
|---|---|---|
| a | **Libellés et définitions dans l'API** (retenue) | une seule source, déjà celle des libellés ; le schéma de l'API change |
| b | Définitions dans un dictionnaire Angular | pas de changement d'API, mais deux endroits à garder d'accord |

Choix de l'utilisateur : retirer les unités des libellés et ajouter les définitions. L'emplacement (a) est mon choix,
car les libellés vivent déjà dans `timeline/service.py` et sont partagés par la matrice et le résumé.

## Design

- **`Row`** (`timeline/service.py`) reçoit un champ `description`. Les libellés perdent leur unité :

| Clé | Libellé | Définition |
|---|---|---|
| `close` | Clôture ajustée | Dernière clôture de la période, ajustée des splits. |
| `return` | Rendement | Variation de la clôture ajustée par rapport à la dernière clôture avant la période. |
| `spread` | Écart au S&P 500 | Rendement de l'actif moins celui de SPY, le fonds qui réplique le S&P 500, sur les mêmes séances, en points de pourcentage. |
| `volume` | Volume ajusté | Nombre de titres échangés sur la période, ajusté des splits, en millions. |
| `fed_funds` | Taux Fed | Taux directeur de la Réserve fédérale américaine, moyenne des valeurs mensuelles de la période. |
| `us10y` | Taux 10 ans | Taux d'emprunt de l'État américain à 10 ans, dernière valeur quotidienne de la période. |
| `inflation` | Inflation sur un an | Hausse de l'indice des prix à la consommation sur un an, au dernier mois connu de la période. |
| `unemployment` | Chômage | Taux de chômage américain, dernier mois connu de la période. |

  Les définitions reprennent les règles de calcul de `2026-12-16-aggregation-engine-design.md`.
- **API** : `MatrixRow` et `MacroChange` exposent `description`. `docs/api/openapi.json` et
  `frontend/src/app/api/schema.d.ts` sont régénérés.
- **Écran** : le libellé de ligne et celui du panneau « Period detail » portent la définition en `title`. L'unité vient
  de `unitLabel`, une seule fois.

## Tests (d'abord)

Aucun libellé de l'API ne contient d'unité ; chaque ligne a une définition non vide ; la matrice affiche l'unité une
seule fois (`Taux Fed %`, `Écart au S&P 500 pts`) ; le `title` est présent ; le panneau suit la même règle.

## À la fin

`docs/STATUS.md`.
