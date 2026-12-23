# Moteur d'agrégation (sous-projet 2b)

_2026-12-16 · statut : livré_

## Intention

Répondre, pour une action : « est-ce elle qui bouge, ou tout le marché, et dans quel contexte macro ? ». Le moteur
transforme les données stockées en une matrice indicateurs × périodes, calculée à la demande. Faits descriptifs
uniquement, aucun conseil.

## Résultat attendu

```
$ python -m meridian.matrix NFLX --granularity month --periods 3 --until 2025-11-30

NFLX, mensuel                 2025-09     2025-10     2025-11
Clôture ajustée                  ...      111.89      107.58
Rendement %                      ...       -6.68       -3.85
Écart au S&P 500 (points)        ...       -9.06       -4.04
Volume ajusté (millions)         ...         ...         ...
Taux Fed %                       ...         ...         ...
Taux 10 ans %                    ...         ...         ...
Inflation sur un an %            ...           -         ...
Chômage %                        ...         ...         ...
```

Les périodes vont de la plus ancienne à la plus récente. `-` : valeur absente. `*` après l'en-tête : période
partielle. La mise en forme est illustrative, les valeurs chiffrées sont réelles.

`--until` choisit la dernière colonne affichée (par défaut, la dernière séance connue). Il ne fait que déplacer la
fenêtre : les valeurs et les splits restent ceux connus aujourd'hui, ce n'est pas une vue as-of.

## Objectifs

- Les 8 lignes ci-dessus, pour toute action ou ETF suivi, en `day`, `week`, `month`, `quarter` et `year`.
- Une requête SQL par ligne, lisible et testable seule.
- Ce qui est commun (splits, dernière valeur connue, découpage en périodes) écrit une seule fois.
- Une fonction Python qui renvoie la matrice en objets, que l'API du sous-projet 3 réutilisera telle quelle.

## Hors périmètre

- Vue « à une date passée » (as-of) : le moteur lit la dernière valeur connue. Les vintages restent en base.
- Périodes fiscales : rien pour les éprouver tant qu'il n'y a pas de fondamentaux.
- PIB (absent des 8 lignes), volatilité et drawdown, dividendes, autre devise que le dollar.
- API, interface graphique, pré-calcul, cache.

## Approches envisagées

| Approche | Pour | Contre |
|---|---|---|
| **1. Une requête par ligne, base commune** (retenue) | se lit d'une traite, rien à combiner | des requêtes voisines |
| 2. Fonctions génériques par méthode + catalogue de lignes | ajouter une ligne = une entrée | combinaisons à comprendre |
| 3. Table de cellules pré-calculée chaque nuit | lecture instantanée | batch, resynchronisation, aucune lenteur mesurée |

Raison (utilisateur) du choix 1 : même avec 50 indicateurs, 50 petites requêtes restent gérables, et on évite la
complexité des stratégies combinées.

## Architecture

```mermaid
flowchart TD
  P[(prices)] --> A[adjusted_prices]
  C[(corporate_actions)] --> A
  O[(observations + vintages)] --> L[latest_values]
  P --> B[matrix_periods]
  A --> Q[une requête SQL par ligne]
  L --> Q
  B --> Q
  Q --> S[service matrice Python]
  S --> CLI[python -m meridian.matrix]
  S -.-> API[API, sous-projet 3]
```

- **Base commune** : fonctions SQL dans une migration.
  - `adjusted_prices(today)` : clôture divisée par le produit des ratios des splits avec
    `trade_date < ex_date <= today`, volume multiplié par ce même produit. Produit exact, pas de flottants.
  - `latest_values()` : pour chaque observation, le dernier vintage (`published_at` puis `revision_number`).
  - `matrix_periods(asset_id, granularity, count, until, today)` : les `count` dernières périodes calendaires qui
    contiennent au moins une séance de l'actif. Semaines ISO (lundi).
- **Inflation** : on calcule sur l'indice non corrigé des variations saisonnières (FRED `CPIAUCNS`), celui du
  chiffre officiel sur un an. C'est une série de plus à charger, à côté de `CPIAUCSL` déjà en base.
- **Lignes** : un fichier SQL par ligne dans `meridian/sql/matrix/`. Chacun rend une valeur ou `null` par période.
- **Registre** : la liste ordonnée des lignes (libellé, fichier, unité) en Python.
- `today` est un paramètre, jamais `current_date`, pour que les tests soient reproductibles.

## Règles de calcul

| Ligne | Règle pour une période |
|---|---|
| Clôture ajustée | clôture ajustée de la dernière séance de la période |
| Rendement % | clôture ajustée de la période / dernière clôture ajustée avant la période, moins 1 |
| Écart au S&P 500 | rendement de l'actif moins rendement de `SPY` entre les mêmes séances, en points |
| Volume ajusté | somme des volumes ajustés des séances |
| Taux Fed % | moyenne des valeurs mensuelles de la période |
| Taux 10 ans % | dernière valeur quotidienne de la période |
| Inflation sur un an % | indice du dernier mois connu de la période / indice du même mois un an avant, moins 1 |
| Chômage % | valeur du dernier mois connu de la période |

- En `day` et `week`, les lignes mensuelles (taux Fed, inflation, chômage) montrent la dernière valeur déjà publiée à la
  fin de la colonne, marquée nouvelle ou reportée (révisé le 2026-12-23, D34, `2026-12-23-daily-macro-design.md`).
- Rendement et écart sont vides s'il n'existe aucune clôture avant la période.
- Inflation vide si le mois de comparaison manque. Octobre 2025 n'a pas d'indice publié : en mensuel, la cellule est
  vide ; en trimestriel, le T4 utilise décembre.
- L'écart compare les deux actifs aux mêmes dates. S'il manque à `SPY` une de ces deux clôtures (actifs rafraîchis
  à des moments différents), la cellule est vide, avec un avertissement.
- Une période est **partielle** si elle n'est pas terminée à `today`, si elle contient la première séance connue de
  l'actif (historique tronqué), ou si aucune séance n'est stockée après elle et que la dernière précède son dernier
  jour ouvré (cours pas rafraîchis). Sa valeur est affichée et marquée.
- Rendements de prix, **sans dividendes**. NFLX n'en verse pas, SPY si : l'écart favorise légèrement l'action.
- L'arrondi (2 décimales) n'a lieu qu'à l'affichage.

## Erreurs

- Actif inconnu ou sans cours : message clair, code de sortie 1.
- `SPY` absent : la ligne d'écart est vide, avec un avertissement qui donne la commande `market add SPY`.
- Série macro non chargée : ligne vide, avec un avertissement.

## Tests

Sur un PostgreSQL réel (D11), avec de petites données écrites dans chaque test et des résultats calculés à la main :

- un split au milieu d'une période ne crée pas de chute de rendement ; un split postérieur à `today` est ignoré ;
- semaine à cheval sur deux années, trimestre, période en cours, première période de l'historique ;
- mois manquant dans l'indice des prix ; valeur révisée (la dernière gagne) ;
- lignes mensuelles vides en `day` et `week`.

Preuve sur données réelles : novembre 2025 de NFLX, clôture 107.58, rendement -3.85 %, écart -4.04 points.

## Décisions à consigner

`D21` : une requête par ligne et une base commune. Remplace « une fonction par méthode d'agrégation » (D4) et amende
D9 (les lignes sont des fichiers SQL derrière le registre, seule la base commune vit en migration). La colonne
`metrics.aggregation_method` n'est pas lue par le moteur.

## Laissé à l'implémentation

Noms internes, forme des objets renvoyés, mise en forme du tableau, signature exacte des requêtes, moyen d'obtenir
le produit exact des ratios.
