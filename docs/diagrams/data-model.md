# Modèle de données — socle et prix réels

_État : décisions D7 à D10 prises (prix bruts dans `prices`, vue unifiée, ingestion idempotente). Actions sur titres et audit des prix ajoutés le 2026-12-15._

```mermaid
erDiagram
    SOURCES ||--o{ OBSERVATIONS : provides
    SOURCES ||--o{ PRICES : provides
    ASSETS ||--o{ OBSERVATIONS : has
    ASSETS ||--o{ PRICES : has
    SOURCES ||--o{ CORPORATE_ACTIONS : provides
    ASSETS ||--o{ CORPORATE_ACTIONS : has
    ASSETS ||--o{ PRICE_REVISIONS : "audited on"
    ASSETS ||--o{ CORPORATE_ACTION_REVISIONS : "audited on"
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
        date listed_on "first listing, nullable"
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
    CORPORATE_ACTIONS {
        int asset_id PK
        date ex_date PK
        text action_type PK "split"
        int source_id FK
        numeric ratio "new shares per old one"
        numeric amount "null for a split"
    }
    PRICE_REVISIONS {
        bigint id PK
        int asset_id FK
        date trade_date
        text operation "update | delete"
        numeric old_close
        numeric old_volume
        numeric new_close "null if delete"
        numeric new_volume "null if delete"
        timestamptz changed_at
    }
    CORPORATE_ACTION_REVISIONS {
        bigint id PK
        int asset_id FK
        date ex_date
        text action_type
        text operation "update | delete"
        numeric old_ratio
        numeric new_ratio "null if delete"
        timestamptz changed_at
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

Les tables `*_revisions` sont remplies par trigger : `price_revisions` à chaque `DELETE` et à chaque `UPDATE` qui change `close` ou `volume`, `corporate_action_revisions` à chaque `DELETE` et à chaque `UPDATE` qui change `ratio`.

## Fondamentaux (EDGAR)

```mermaid
erDiagram
    assets ||--o{ asset_identifiers : "identifié par"
    assets ||--o| asset_fiscal_calendar : "fin d'exercice"
    assets ||--o{ observations : "a"
    asset_identifiers {
        int asset_id PK
        text scheme PK "cik, plus tard isin ou lei"
        text value
    }
    asset_fiscal_calendar {
        int asset_id PK
        text fiscal_year_end "MMDD"
    }
```

Les faits (trimestre, cumuls, année) sont des observations à une seule version, datées du dépôt. Le trimestre 4, le cumul
sur 12 mois et la variation se calculent à la lecture (`fund_quarters`, `fund_ttm`, `fund_yoy`).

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
    P1 --> N[Données normalisées]
    P2 --> N
    N --> ING[Ingestion]
    ING --> DB[(PostgreSQL)]
```

Dans `v_observations`, un prix a `published_at` = fin du jour UTC de `trade_date` et `revision_number` = 0.

Prix et splits (sous-projet « prix réels ») :

```mermaid
flowchart LR
    CLI[meridian.market add / refresh] --> SVC[PriceService]
    SVC --> AD[AssetDirectory]
    SVC --> PP[PriceProvider]
    SVC --> CA[CorporateActionProvider]
    AD -.-> M[MassiveProvider]
    PP -.-> M
    CA -.-> M
    M --> API[API Massive]
    SVC --> REPO[Repositories] --> DB[(PostgreSQL)]
```

## Lecture « as-of » (que savait-on à la date D)

Pour chaque observation, on prend le vintage le plus récent avec `published_at <= D`.

Deux modes (D10) : **strict** ignore les vintages `collected` dont la date de collecte est postérieure à D (donnée inconnue à D), **souple** les accepte et les signale.

## Métriques brutes et dérivées

`metrics` est le catalogue de tout ce qui peut s'afficher. Seules les métriques `raw` ont des données stockées (`PRICE_CLOSE`, `REVENUE`, `CPI`…). Les `derived` (`PRICE_RETURN`, `REVENUE_GROWTH`…) sont calculées à la volée en SQL à partir des brutes (D4).

## Hors périmètre du sous-projet 1 (présentes dans la spec, pas encore conçues)

- `time_dimension` (calendrier et exercices fiscaux) : sous-projet 2
- `events` : extension
- `relationships` (actif ↔ pays, secteur, indices, expositions macro) : extension
