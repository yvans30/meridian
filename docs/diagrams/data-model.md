# Modèle de données — sous-projet 1 (socle)

_État : décisions D7 à D10 prises (prix bruts dans `prices`, vue unifiée, ingestion idempotente). Mis à jour le 2026-10-16._

```mermaid
erDiagram
    SOURCES ||--o{ OBSERVATIONS : provides
    SOURCES ||--o{ PRICES : provides
    ASSETS ||--o{ OBSERVATIONS : has
    ASSETS ||--o{ PRICES : has
    METRICS ||--o{ OBSERVATIONS : measures
    OBSERVATIONS ||--o{ OBSERVATION_VINTAGES : "revised as"

    SOURCES {
        int id PK
        text provider
        text name
        text license
    }
    ASSETS {
        int id PK
        text ticker
        text name
        text asset_type
        text country
        text currency
    }
    METRICS {
        int id PK
        text code
        text name
        text category
        text unit
        text kind "raw | derived"
        text nature "stock | flow"
        text aggregation_method
    }
    PRICES {
        int asset_id PK
        date trade_date PK
        int source_id FK
        numeric close
        numeric volume
    }
    OBSERVATIONS {
        bigint id PK
        int asset_id FK
        int metric_id FK
        int source_id FK
        date period_start "null for a stock"
        date period_end
    }
    OBSERVATION_VINTAGES {
        bigint id PK
        bigint observation_id FK
        numeric value
        timestamptz published_at
        text published_at_source "source | collected"
        smallint revision_number
    }
    INGESTION_RUNS {
        bigint id PK
        int source_id FK
        text scope
        text status
        text error
        timestamptz started_at
        timestamptz finished_at
    }
```

## Chemin de lecture

```mermaid
flowchart LR
    API[Requête timeline] --> ENG[Moteur d'agrégation]
    ENG --> V[/v_observations/]
    V -->|UNION ALL| OBS[(observations + vintages)]
    V -->|UNION ALL| PRICES[(prices)]
```

```mermaid
flowchart LR
    FRED[FRED / ALFRED] --> P1[FredProvider]
    EDGAR[SEC EDGAR] --> P2[EdgarProvider (non construit)]
    PRICE[Source de prix] --> P3[PriceProvider (non construit)]
    P1 --> N[Données normalisées]
    P2 --> N
    P3 --> N
    N --> ING[Ingestion]
    ING --> DB[(PostgreSQL)]
```

Dans `v_observations`, un prix a `published_at` = fin du jour UTC de `trade_date` et `revision_number` = 0.

## Lecture « as-of » (que savait-on à la date D)

Pour chaque observation, on prend le vintage le plus récent avec `published_at <= D`.

Deux modes (D10) : **strict** ignore les vintages `collected` dont la date de collecte est postérieure à D (donnée inconnue à D), **souple** les accepte et les signale.

## Métriques brutes et dérivées

`metrics` est le catalogue de tout ce qui peut s'afficher. Seules les métriques `raw` ont des données stockées (`PRICE_CLOSE`, `REVENUE`, `CPI`…). Les `derived` (`PRICE_RETURN`, `REVENUE_GROWTH`…) sont calculées à la volée en SQL à partir des brutes (D4).

## Hors périmètre du sous-projet 1 (présentes dans la spec, pas encore conçues)

- `time_dimension` (calendrier et exercices fiscaux) : sous-projet 2
- `events` : extension
- `relationships` (actif ↔ pays, secteur, indices, expositions macro) : extension
