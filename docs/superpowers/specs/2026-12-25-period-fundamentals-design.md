# Détail de période : les fondamentaux de la plage

_2026-12-25 · statut : approuvée (autonomie) · ticket #20_

## Intention

Le panneau « Period detail » dit ce que le prix et la macro ont fait sur la plage, rien de la société. On ajoute
deux blocs descriptifs, sans jugement : l'état des chiffres sur 12 mois au début et à la fin de la plage, et les
dépôts SEC publiés dedans.

## Approches

| Approche | Retenue ? | Pourquoi |
|---|---|---|
| Deux blocs dans `/summary` : `fundamentals` (avant → après, comme la macro) et `filings` (dépôts de la plage) | oui | même lecture que la macro, une requête de plus par dépôt seulement |
| Recalculer côté écran à partir des cellules de la matrice | non | la matrice ne couvre que les colonnes affichées et sa granularité ; dupliquerait la logique SQL |
| Lister tous les montants de chaque dépôt (22 lignes) | non | trop dense pour un panneau de 24 rem |

## Règles

- **Avant** : valeur déjà déposée la veille du début de la plage ; **après** : valeur déposée au plus tard à la fin
  (ou aujourd'hui pour une plage en cours). Même règle de connaissance que la matrice (date de dépôt).
- Lignes : revenu, résultat net, marge d'exploitation et free cash flow, sur 12 mois.
- Dépôts : chaque trimestre dont le chiffre d'affaires a été déposé dans la plage (trimestre clos depuis moins de
  200 jours avant le début, pour ignorer les anciens trimestres repris dans un 10-K), avec revenu et résultat net du
  trimestre et leur variation sur un an, et le résultat par action (absent au 4e trimestre, D31).
- Une action sans fondamentaux (ETF) : deux listes vides, rien d'affiché.
- Libellés et définitions viennent des lignes de la matrice, dans la langue demandée (D38).

## Vérification

Pytest sur ZZA (dépôts du 2025-07-25 et du 2025-11-05) : plage qui contient le second dépôt, plage sans dépôt,
anglais (`Q4 2025`), ETF sans fondamentaux. Vitest : blocs affichés, absents sans données, textes dans les deux
langues. NFLX réel.
