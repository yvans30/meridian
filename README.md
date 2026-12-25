# Meridian

Matrice métriques × temps pour explorer un actif financier. Voir `CLAUDE.md` et `docs/STATUS.md`.

## Démarrage

```bash
brew install dbmate
cp .env.example .env                  # puis renseigner FRED_API_KEY, MASSIVE_API_KEY et SEC_USER_AGENT
docker compose up -d db
dbmate up
python3 -m venv backend/.venv && source backend/.venv/bin/activate
pip install -e "backend[dev]"
cd backend && pytest                  # Docker doit tourner
ruff check .                          # lint seulement, pas de formateur automatique
```

Ingestion : dbmate lit `.env` lui-même, pas la commande Python. Exporter les variables d'abord :

```bash
set -a; source .env; set +a
python -m meridian.ingest US_GDP
```

Cours et splits (actions et ETF américains cotés en USD), mêmes variables exportées :

```bash
python -m meridian.market add NFLX    # commence à suivre NFLX et charge deux ans de cours et ses splits
python -m meridian.market refresh     # actualise toutes les actions suivies (ou une seule : refresh NFLX)
```

Fondamentaux des actions américaines (SEC EDGAR ; `SEC_USER_AGENT` doit contenir un contact, la SEC l'exige) :

```bash
python -m meridian.ingest_edgar NFLX  # l'action doit déjà être suivie ; rejouable sans doublon
python -m meridian.matrix NFLX        # ajoute 22 lignes « fondamentaux » ; * marque une valeur nouvelle
```

Code de sortie : 0 si tout a réussi, 1 si au moins une action a échoué, 2 s'il manque une variable d'environnement.

## Matrice

```bash
python -m meridian.matrix NFLX                                   # 12 derniers mois
python -m meridian.matrix NFLX --granularity week --periods 8
python -m meridian.matrix NFLX --until 2025-11-30 --periods 3
```

`*` : période partielle. `-` : valeur absente.

## API

```bash
dbmate up
python -m meridian.api                 # http://127.0.0.1:8000, documentation sur /docs
python -m meridian.api --openapi > ../docs/api/openapi.json   # depuis backend/, après un changement de forme
```

`GET /assets`, `GET /assets/{ticker}/matrix`, `GET /assets/{ticker}/summary?from=AAAA-MM-JJ&to=AAAA-MM-JJ`.

## Écran

```bash
set -a; source .env; set +a
backend/.venv/bin/python -m meridian.api      # un terminal : l'API sur 127.0.0.1:8000
cd frontend && npm install && npm start       # un autre : http://localhost:4200, relaie /api vers l'API
npm test                                       # depuis frontend/
```

## Déploiement (Docker)

Tout dans des conteneurs : PostgreSQL, migrations dbmate, API, écran servi par nginx (qui relaie `/api` vers l'API).

```bash
cp deploy/.env.example deploy/.env    # mot de passe de la base, port de l'écran (8080 par défaut)
cp .env.example .env                  # clés FRED et Massive, SEC_USER_AGENT : lues par le rafraîchissement
cd deploy && docker compose up -d --build            # http://localhost:8080
docker compose run --rm jobs python -m meridian.market add NFLX   # suivre une action (SPY sert de référence)
docker compose run --rm jobs                         # cours, séries macro et fondamentaux de toutes les actions
```

Le service `scheduler` rafraîchit tout seul chaque jour ouvré à 23:30 UTC, après la clôture américaine
(`MERIDIAN_REFRESH_AT` dans `deploy/.env` pour changer l'heure). Son journal : `docker compose logs scheduler`.
Pour forcer un passage : `docker compose exec scheduler python -m meridian.refresh`.

Une action se suit ou se retire depuis la barre de l'écran (champ « Ticker », bouton « Retirer ») ; les écritures ne
sont acceptées que depuis `localhost` ou `127.0.0.1` (`MERIDIAN_ALLOWED_HOSTS` pour une autre adresse).

L'écran n'est exposé que sur `127.0.0.1` : il n'y a pas d'authentification, ne pas l'ouvrir sur Internet tel quel.

## Intégration et livraison continues

`.github/workflows/ci.yml` tourne à chaque push et pull request : ruff et pytest (PostgreSQL jetable lancé par
testcontainers) pour le backend, contrat des types, tests et build pour l'écran. Sur `main` au vert, trois images sont
publiées sur `ghcr.io/yvans30` : `meridian-api`, `meridian-web` et `meridian-migrations`, taguées du commit et `latest`.

Pour déployer ces images au lieu de construire sur place (paquets privés : `docker login ghcr.io` d'abord, avec un jeton
qui a `read:packages`) :

```
cd deploy
docker compose -f compose.yaml -f compose.images.yaml pull
docker compose -f compose.yaml -f compose.images.yaml up -d
```

`MERIDIAN_TAG=<sha>` dans `deploy/.env` fige une version ; revenir en arrière, c'est remettre le tag précédent.
