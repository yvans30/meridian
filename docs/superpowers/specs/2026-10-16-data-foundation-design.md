# Socle de données — spec de design

_Sous-projet 1 de `docs/ROADMAP.md`. Statut : à relire par l'utilisateur. Date : 2026-10-16._
_Décisions sources : D1 à D13 de `docs/DECISIONS.md`. Schéma de référence : `docs/diagrams/data-model.md`._

## 1. Objectif

Un socle de données bitemporel qui stocke des observations financières avec leur date de mesure ET leur date de
publication, et qui sait répondre à deux questions : « quelle est la donnée aujourd'hui ? » et « quelle information
était disponible à la date D ? ». Il n'y a pas d'UI dans ce sous-projet.

**Critère de réussite.** On charge l'historique réel du PIB réel américain (FRED/ALFRED, série révisée), et une requête
as-of renvoie pour un même trimestre deux valeurs différentes selon la date demandée (avant et après une révision).
Tous les tests passent sur un PostgreSQL jetable.

## 2. Périmètre

Dans le périmètre :
- schéma PostgreSQL, vue `v_observations`, requête as-of en deux modes ;
- interface `Provider` et `FredProvider` (macro) ;
- ingestion idempotente et table `ingestion_runs` ;
- modèle de domaine Python, repositories psycopg 3 et fichiers SQL ;
- migrations dbmate, Docker Compose, tests.

Hors périmètre (sous-projets suivants ou extensions) : fonctions d'agrégation et `time_dimension` (sous-projet 2), API
de timeline (3), front (4), EDGAR, prix réels, événements, estimations EPS, prix ajustés des splits et dividendes.

## 3. Architecture

```mermaid
flowchart LR
    FRED[FRED / ALFRED] --> FP[FredProvider]
    FP --> NR[NormalizedRecord]
    NR --> ING[Ingestion]
    ING --> REPO[Repositories]
    REPO --> DB[(PostgreSQL)]
    DB --> V[/v_observations/]
    V --> ASOF[Requête as-of]
```

Les providers ne touchent jamais la base. L'ingestion est le seul composant qui écrit.

Structure du dépôt :

```
meridian/
  docker-compose.yml        PostgreSQL 16
  db/migrations/            migrations dbmate (SQL pur)
  backend/
    pyproject.toml
    src/meridian/
      domain/               types de domaine (Asset, Metric, Observation, Vintage, NormalizedRecord)
      providers/            interface Provider, fred.py
      ingestion/            logique d'idempotence et de révision
      repositories/         interfaces et implémentations psycopg
      sql/                  fichiers SQL des requêtes
    tests/
```

Valeurs par défaut supposées, à corriger si besoin : PostgreSQL 16, Python 3.12.

## 4. Schéma

Le diagramme ER fait foi : `docs/diagrams/data-model.md`. Règles complémentaires :

- `observations` est unique sur `(asset_id, metric_id, source_id, period_start, period_end)`, avec
  `NULLS NOT DISTINCT` (PostgreSQL 15+) car `period_start` est nul pour une métrique `stock`.
- `observation_vintages` est unique sur `(observation_id, published_at)` et sur `(observation_id, revision_number)`.
  Une révision est toujours une nouvelle ligne, jamais un `UPDATE`.
- `metrics.kind` vaut `raw` ou `derived`. Seules les `raw` ont des données stockées. `nature` vaut `stock` ou `flow`.
- Convention macro : chaque série macro est un `asset` de type `RATE` ou `ECONOMIC_INDICATOR` (pays `USA`) qui porte une
  seule métrique (`FED_FUNDS`, `US10Y`, `CPI`, `UNEMPLOYMENT`, `GDP`).
- `prices(asset_id, trade_date, source_id, close, volume)` a pour clé primaire `(asset_id, trade_date)` et ne contient
  que le prix brut. Aucune donnée de prix réelle n'est chargée dans ce sous-projet : la table et la vue sont créées et
  testées sur des données de test.

### Vue `v_observations`

Elle expose avec les mêmes colonnes les vintages et les prix. Pour un prix, `published_at` est la fin du jour de
`trade_date` en UTC (simplification : les heures de clôture par place sont hors périmètre), `published_at_source` vaut
`source` et `revision_number` vaut 0. `close` et `volume` deviennent deux lignes, pour les métriques `PRICE_CLOSE` et
`VOLUME`.

```sql
create view v_observations as
select o.asset_id, o.metric_id, o.source_id, o.period_start, o.period_end,
       v.value, v.published_at, v.published_at_source, v.revision_number
from observations o join observation_vintages v on v.observation_id = o.id
union all
select p.asset_id, m.id, p.source_id, null::date, p.trade_date, p.close,
       (p.trade_date + 1)::timestamp at time zone 'UTC', 'source', 0::smallint
from prices p join metrics m on m.code = 'PRICE_CLOSE';
```

Ce croquis montre la branche `PRICE_CLOSE`. La branche `VOLUME` est identique, avec `p.volume` et `m.code = 'VOLUME'`.

### Requête as-of

Pour chaque observation, on garde le vintage le plus récent selon le mode :

- **strict** : `published_at <= :d`. Une donnée dont la date n'est que celle de collecte et qui a été collectée après
  `:d` est inconnue à `:d`, donc ignorée.
- **souple** : le résultat strict ; une observation sans aucun vintage connu à `:d` retombe sur son plus ancien
  vintage `collected`, signalé `date_approximate`. Un vintage `source` postérieur à `:d` n'est jamais renvoyé.

```sql
select distinct on (asset_id, metric_id, source_id, period_start, period_end) *
from v_observations
where published_at <= :d
order by asset_id, metric_id, source_id, period_start, period_end, published_at desc, revision_number desc;
```

(le mode souple ajoute le repli sur le plus ancien vintage `collected` et l'indicateur.)

## 5. Interface Provider et modèle de domaine

```python
class Provider(Protocol):
    name: str
    publishes_exact_dates: bool

    def fetch(self, request: FetchRequest) -> Iterable[NormalizedRecord]: ...
```

`NormalizedRecord` (Pydantic) : `asset_ticker`, `metric_code`, `period_start` (nul pour un stock), `period_end`,
`value` (Decimal), `published_at` (nul si la source ne le fournit pas). `FetchRequest` : série ou actif, plage de dates.

Le modèle de domaine contient `Asset`, `Metric`, `Observation`, `Vintage`. Les repositories sont des interfaces
(`ObservationRepository`, `AssetRepository`, `MetricRepository`, `SourceRepository`,
`IngestionRunRepository`) implémentées avec psycopg 3 et des fichiers SQL. Pas d'ORM (D12).

## 6. Ingestion

Algorithme par enregistrement normalisé :

1. Résoudre l'actif et la métrique ; erreur de run si inconnus.
2. Insérer l'observation si elle n'existe pas (`on conflict do nothing`), récupérer son identifiant.
3. Si `published_at` est fourni (`published_at_source = 'source'`) : insérer le vintage avec cette date ; si un vintage
   `(observation_id, published_at)` existe déjà, ne rien faire.
4. Sinon (`published_at_source = 'collected'`) : comparer la valeur au dernier vintage ; si elle est identique, ne rien
   faire ; sinon (ou si aucun vintage n'existe) insérer un vintage avec `published_at` = heure de collecte.
5. `revision_number` = numéro d'ordre par `published_at` croissant au sein de l'observation.

Chaque passage crée une ligne `ingestion_runs` (source, périmètre, statut `running`/`succeeded`/`failed`, erreur,
horodatages). Il n'y a pas de file de retry : réessayer, c'est relancer le même job (D10).

Limite connue : l'insertion tardive d'un vintage plus ancien que des vintages déjà présents n'est pas gérée. On suppose
que la première charge d'une série ramène tout son historique.

## 7. FredProvider

Premières séries : taux des fonds fédéraux, rendement du Trésor à 10 ans, CPI, chômage, PIB réel. FRED fournit les
dates de révision via ALFRED, donc `publishes_exact_dates = True`. Les identifiants de séries et les paramètres exacts
de l'API (dont les paramètres de période temps réel) sont à **vérifier dans la documentation FRED à l'implémentation**,
pas à supposer. Une clé d'API FRED est requise, lue dans l'environnement et jamais commitée.

## 8. Tests (D11)

Un seul conteneur PostgreSQL par session de tests, une transaction annulée à la fin de chaque test.

| Couche | Test |
|---|---|
| Providers | réponses HTTP enregistrées, aucun appel réseau |
| Ingestion | deux passages identiques n'ajoutent rien ; une valeur révisée ajoute un vintage ; `published_at_source` correct ; un run échoué est tracé |
| Vue et as-of | jeu minuscule dont le résultat est connu à la main : avant et après révision, mode strict contre souple, prix dans la vue |
| Contraintes | doublons rejetés, un vintage ne peut pas être modifié par l'ingestion |

## 9. Questions ouvertes

- **Prix brut ou ajusté** : traité dans le sous-projet 2 (ajustement des splits et dividendes calculé à la volée).
- **Performance d'ingestion** : non mesurée ; si le volume pose problème, comparer `executemany` et `COPY`.
- **Seuil de revue de la vue** : si une requête de lecture de prix devient trop lente, réexaminer D8.
- **Heures de clôture par place** : simplifiées à la fin du jour UTC.
