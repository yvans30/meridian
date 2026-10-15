# Meridian

Matrice métriques × temps pour explorer un actif financier. Voir `CLAUDE.md` et `docs/STATUS.md`.

## Démarrage

```bash
brew install dbmate
cp .env.example .env                  # puis renseigner FRED_API_KEY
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
