# Prix réels — spec de design (sous-projet 2a)

_Statut : approuvée. Date : 2026-12-15. Décisions sources : D8, D10, D14 à D20 de `docs/DECISIONS.md`._

Les points marqués **(proposé)** n'ont pas été discutés : ils sont à confirmer à la relecture.

## 1. Intention

Charger de vrais cours quotidiens et de vrais splits, pour que le moteur d'agrégation (2b) soit conçu sur des données
réelles et non sur des données arrangées.

**Critère de réussite**

1. `add NFLX` crée l'actif et charge environ 500 séances et les splits.
2. La clôture du 2025-11-14 vaut 1112.17 (brute) et un split de ratio 10 est enregistré au 2025-11-17.
3. Un `refresh` immédiat n'ajoute et ne modifie rien, et `price_revisions` reste vide.
4. Une modification faite à la main sur `prices` crée une ligne dans `price_revisions`.
5. Un split dont la date change chez le fournisseur (test) ne laisse qu'une ligne en base, et l'ancienne est archivée.
6. Tous les tests passent, sans appel réseau.

## 2. Périmètre

**Dans le périmètre :** interfaces de source par type de donnée, `MassiveProvider`, tables `corporate_actions`,
`price_revisions` et `corporate_action_revisions`, service d'ajout d'un actif, commandes `add` et `refresh`.

**Hors périmètre :** ajustement des splits et agrégation (2b), dividendes, calendrier fiscal, devises, open/high/low,
données intrajournalières, ajout depuis l'IHM (sous-projets 3 et 4).

**À éviter :** un prix ajusté stocké en base, ou une ancienne valeur perdue sans trace.

## 3. Approches

| Sujet | Retenu | Écarté | Raison |
|---|---|---|---|
| Fournisseur | Massive, gratuit | Tiingo (conservation interdite), EODHD (1 an), Twelve Data (pas de splits) | D15 |
| Splits | prix brut + table à part, ajustement à la lecture | prix ajusté, ou les deux | D16 : on stocke l'histoire |
| Correction d'un cours | écraser, auditer par trigger | ignorer ; as-of qui lit l'archive | D18 |
| Split déplacé ou annulé | synchroniser sur la liste du fournisseur, avec audit | futur seulement ; signaler sans effacer | D20 : pas de split compté deux fois |
| Ajout d'un actif | un service, appelé par une commande | une migration par action | D19 : l'IHM l'appellera plus tard |

## 4. Architecture

```mermaid
flowchart LR
    CLI[commandes add / refresh] --> SVC[Service des prix]
    SVC --> AD[AssetDirectory]
    SVC --> PP[PriceProvider]
    SVC --> CA[CorporateActionProvider]
    AD -.-> M[MassiveProvider]
    PP -.-> M
    CA -.-> M
    M --> API[API Massive]
    SVC --> REPO[Repositories] --> DB[(PostgreSQL)]
```

Comme au sous-projet 1 : les providers ne touchent jamais la base, les requêtes vivent dans des fichiers SQL, pas d'ORM.

L'actuel `Provider` est renommé `ObservationProvider`. `FredProvider` et l'ingestion macro ne changent pas de
comportement.

```python
class PriceProvider(Protocol):
    name: str
    def fetch_prices(self, request: FetchRequest) -> Iterable[PriceRecord]: ...

class CorporateActionProvider(Protocol):
    name: str
    def fetch_actions(self, ticker: str) -> Iterable[CorporateAction]: ...

class AssetDirectory(Protocol):
    def lookup(self, ticker: str) -> AssetInfo | None: ...
```

## 5. Schéma

Une nouvelle migration ; les migrations existantes ne sont pas modifiées. `prices` reste telle quelle.

```mermaid
erDiagram
    ASSETS ||--o{ PRICES : has
    ASSETS ||--o{ CORPORATE_ACTIONS : has
    ASSETS ||--o{ PRICE_REVISIONS : "audited on"
    ASSETS ||--o{ CORPORATE_ACTION_REVISIONS : "audited on"
    CORPORATE_ACTIONS {
        int asset_id PK
        date ex_date PK
        text action_type PK "split"
        int source_id FK
        numeric ratio "nouvelles actions par ancienne"
        numeric amount "nul pour un split"
    }
    PRICE_REVISIONS {
        bigint id PK
        int asset_id FK
        date trade_date
        text operation "update | delete"
        numeric old_close
        numeric old_volume
        numeric new_close "nul si delete"
        numeric new_volume "nul si delete"
        timestamptz changed_at
    }
    CORPORATE_ACTION_REVISIONS {
        bigint id PK
        int asset_id FK
        date ex_date
        text action_type
        text operation "update | delete"
        numeric old_ratio
        numeric new_ratio "nul si delete"
        timestamptz changed_at
    }
```

- `action_type` n'accepte que `split`, et un split exige `ratio > 0`.
- Le trigger écrit dans `price_revisions` à chaque `DELETE`, et à chaque `UPDATE` qui change `close` ou `volume`.
- Un second trigger écrit dans `corporate_action_revisions` à chaque `DELETE`, et à chaque `UPDATE` qui change `ratio`.
- La migration ajoute la source `massive`.
- `docs/diagrams/data-model.md` est mis à jour dans le même commit.

## 6. Comportement

**`add <TICKER>`** : chercher le ticker, créer l'actif, charger les cours et les splits, en une seule transaction. Un
ticker inconnu donne une erreur et rien n'est créé. Relancé sur un actif existant, il se comporte comme `refresh`.

**`refresh [<TICKER>]`** : recharge toute la fenêtre disponible d'une action, ou de toutes les actions suivies. Un actif
est suivi s'il est de type `STOCK` ou `ETF`. **(proposé)** Une action en échec n'arrête pas les suivantes.

**Écriture d'un cours** : absent, on l'insère ; identique, rien ; différent, on écrase (le trigger archive). Une séance
absente de la réponse n'est **jamais** supprimée : la fenêtre gratuite de deux ans glisse, nos données restent.

**Splits** : on enregistre tous ceux que Massive renvoie, y compris anciens ou annoncés pour plus tard.
La liste de Massive fait foi pour l'actif : on insère les nouveaux, on écrase un ratio différent, et on supprime les
splits de la source `massive` qu'elle ne renvoie plus (une date corrigée = une suppression et un ajout). Le trigger
archive. La synchronisation n'a lieu qu'après lecture complète de toutes les pages, et **jamais sur une réponse vide** :
on le signale alors, sans rien effacer.

**Séance du jour** **(proposé)** : on ne charge que les dates antérieures à aujourd'hui (heure de New York), pour ne pas
stocker une clôture provisoire.

**Réponses refusées** : une barre de week-end ou antérieure à la fenêtre demandée, un split en double (même date) ou
d'un
autre ticker font échouer l'action, sans rien écrire.

**Actifs acceptés** **(proposé)** : actions ordinaires (`STOCK`) et `ETF` américains, en USD. Le reste est refusé.

**Journal** : chaque passage crée une ligne `ingestion_runs` avec le nombre de lignes insérées et modifiées affiché par
la commande. **(proposé)** `finished_at` passe à `clock_timestamp()`, sinon la durée vaut toujours zéro.

## 7. MassiveProvider

Base `https://api.massive.com`, clé `MASSIVE_API_KEY` lue dans l'environnement, envoyée dans l'en-tête
`Authorization: Bearer`, jamais dans l'URL, un message d'erreur ou un commit.

| Besoin | Appel | Vérifié le 2026-12-15 |
|---|---|---|
| Cours bruts | `/v2/aggs/ticker/{t}/range/1/day/{de}/{à}?adjusted=false&limit=50000` | oui |
| Splits | `/v3/reference/splits?ticker={t}` | oui |
| Description d'un actif | `/v3/reference/tickers/{t}` | oui |

- `c` = clôture, `v` = volume, `t` = millisecondes ; la date de séance est la date UTC de `t`. Deux formes observées :
  04:00 ou 05:00 UTC (minuit à New York) pour la plupart des barres, 02:00 UTC pour les récentes, soit 21:00 la
  veille à New York : la date de New York les décalait d'un jour.
- `ratio = split_to / split_from`, `ex_date = execution_date`.
- Les nombres sont lus en `Decimal`, jamais en `float`.
- Le statut `DELAYED` est normal en gratuit. Les pages suivantes (`next_url`) sont suivies, 100 au plus.
- **(proposé)** Quota de 5 appels par minute : sur un HTTP 429, le provider attend puis réessaie, trois fois au plus. Ce
  n'est pas une file de retry (D10).

## 8. Tests

Mêmes règles que D11. Réponses HTTP enregistrées ou fabriquées à la forme de Massive, PostgreSQL jetable. À couvrir :
split, split déplacé ou retiré, réponse vide ou interrompue, séance du jour ignorée, ticker inconnu sans trace,
rechargement sans effet, correction archivée, suppression
archivée, séance disparue conservée, 429, clé absente des messages d'erreur.

## 9. Limites connues

- **As-of des prix** : après une correction, la vue présente la valeur corrigée comme connue dès le lendemain de la
  séance. Accepté tant que Meridian décrit le passé ; à revoir (archive lue par l'as-of) si les corrections sont
  fréquentes.
- **Dernier split annulé** : si c'était le seul, la réponse est vide et la ligne reste. Elle se retire à la main.
- **Licence** : usage personnel seulement. Les conditions de Massive demandent de supprimer les données à l'expiration
de
  l'abonnement ; leur effet sur les jours sortis de la fenêtre de deux ans n'est pas établi.
- **Pour le 2b** : un prix vu à la date D ne s'ajuste que des splits exécutés à D.
