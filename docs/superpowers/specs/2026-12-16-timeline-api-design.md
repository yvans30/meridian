# API de timeline (sous-projet 3)

_2026-12-16 · statut : à approuver_

## Intention

Donner à l'écran Angular (sous-projet 4) tout ce qu'il affiche : la liste des actions suivies, la matrice d'une action
et le résumé d'une plage de colonnes sélectionnée (panneau « Period detail »). L'écran ne calcule rien.

## Objectifs et limites

- Trois appels en lecture seule, FastAPI (D2), qui réutilisent `build_matrix` et la base SQL du 2b.
- Usage local, un seul utilisateur : écoute sur `127.0.0.1`, sans authentification ni CORS (l'écran passera par le
  proxy de développement d'Angular).
- Hors périmètre : ajout d'actif par l'API, événements, fondamentaux, P/E, VIX, volatilité, pire chute, cache, pool
  de connexions, pagination. Rien de tout cela sans besoin constaté.

## Architecture

```mermaid
flowchart LR
  UI[Angular, sous-projet 4] -->|JSON| API[meridian.api, FastAPI]
  CLI[meridian.matrix] --> S[timeline: build_matrix, build_summary]
  API --> S
  S --> SQL[fonctions et requêtes SQL] --> DB[(PostgreSQL)]
```

`python -m meridian.api` (ou `uvicorn`) lit `DATABASE_URL`. Une connexion par requête.

## Les trois appels

### `GET /assets`

Les actions et ETF qui ont des cours, triés par ticker.

```json
[{"ticker": "NFLX", "name": "Netflix, Inc.", "type": "STOCK", "currency": "USD",
  "first_session": "2024-12-16", "last_session": "2026-12-15"}]
```

### `GET /assets/{ticker}/matrix?granularity=month&periods=12&until=2025-11-30`

Mêmes paramètres, mêmes valeurs par défaut et mêmes règles que la commande. `periods` vaut au moins 1.

```json
{"asset": {"ticker": "NFLX", "name": "Netflix, Inc.", "currency": "USD"}, "granularity": "month",
 "periods": [{"start": "2025-11-01", "end": "2025-11-30", "partial": false}],
 "rows": [{"key": "return", "label": "Rendement %", "unit": "percent", "values": [-3.85]}],
 "warnings": []}
```

- Une entrée de `values` par période, dans le même ordre ; `null` si absente.
- Les nombres sont des **nombres JSON** (pas des chaînes), non arrondis : l'écran arrondit.
- `unit` : `usd`, `percent`, `points` ou `shares`. Le volume est en actions, pas en millions.

### `GET /assets/{ticker}/summary?from=2026-04-01&to=2026-09-30`

Ce qui a changé sur une plage. L'écran envoie le `start` de la première colonne choisie et le `end` de la dernière.

```json
{"asset": {"ticker": "NFLX", "name": "Netflix, Inc.", "currency": "USD"},
 "from": "2026-04-01", "to": "2026-09-30", "partial": false,
 "return": -27.63, "benchmark_return": 17.26, "spread": -44.89,
 "macro": [{"key": "us10y", "label": "Taux 10 ans %", "unit": "percent", "before": 4.30, "after": 5.29}],
 "warnings": []}
```

| Champ | Règle |
|---|---|
| `return` | dernière clôture ajustée de la plage / dernière clôture ajustée avant `from`, moins 1 |
| `benchmark_return` | même calcul pour `SPY`, **aux deux mêmes dates** ; `null` s'il en manque une |
| `spread` | `return` moins `benchmark_return`, en points |
| `macro[].before` | dernière valeur connue dont la période finit avant `from` |
| `macro[].after` | dernière valeur dont la période finit entre `from` et `to` ; `null` s'il n'y en a pas |
| `partial` | même règle que pour une colonne, appliquée à la plage |

- Sans clôture avant `from` (tout début de l'historique), `return`, `benchmark_return` et `spread` valent `null`.
- Inflation : le dernier mois qui a un indice ; `null` si le même mois un an avant manque.
- `warnings` : mêmes avertissements que la matrice mensuelle (SPY absent ou incomplet, série macro absente ou arrêtée
  trop tôt).

`macro` contient, dans l'ordre : taux Fed, taux 10 ans, inflation sur un an, chômage. Taux Fed, inflation et chômage
sont des valeurs **mensuelles**, et non la moyenne affichée dans une colonne trimestrielle ou annuelle.

## Erreurs

| Cas | Code | Message |
|---|---|---|
| ticker inconnu ou sans cours | 404 | dit comment l'ajouter : `market add <TICKER>` |
| aucune séance dans la plage ou avant `until` | 404 | donne la date demandée |
| paramètre invalide, `from` après `to` | 422 | précise le paramètre |
| base injoignable | 503 | sans l'adresse ni le mot de passe |

Le corps d'une erreur est `{"detail": "..."}`. La commande `meridian.matrix` reprend le même message pour un ticker
sans cours, qui ne dit aujourd'hui pas quoi faire.

## Approches envisagées : forme de la matrice

| Approche | Pour | Contre |
|---|---|---|
| **Par lignes** (retenue) | la forme de la grille et de `build_matrix` ; libellés et unités avec leurs valeurs | lire une période entière demande un index |
| Par colonnes (spec de départ) | une période est un bloc | l'écran doit pivoter et connaître l'ordre des lignes |
| Liste de cellules | très générique | tout est à reconstruire côté écran |

Raison (utilisateur) : par lignes, les données des indicateurs ne se mélangent pas.

## Tests

- Sur un PostgreSQL réel (D11), avec `today` et la connexion injectés dans l'application.
- Un cas de référence par appel, comparé en entier (JSON complet), et chaque ligne du tableau des erreurs.
- Contrat : le schéma OpenAPI est committé dans `docs/api/openapi.json` ; un test échoue s'il change sans que ce
  fichier soit mis à jour.

Preuve sur données réelles : la matrice de NFLX à `until=2025-11-30` redonne 107.58, -3.85 et -4.04 ; le résumé
d'avril à septembre 2026 redonne un rendement de -27.63 % et un taux à 10 ans de 4.30 puis 5.29.

## Décisions à consigner

`D23` : réponse de la matrice par lignes. L'exemple §6.16 de la spec de départ n'est pas suivi.

## Laissé à l'implémentation

Découpage des modules, noms des modèles, requêtes SQL du résumé (dans l'esprit de D21 : une par sujet, base commune
réutilisée), port, documentation du README.
