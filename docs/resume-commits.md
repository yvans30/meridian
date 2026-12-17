# Résumé des commits de Meridian

Ce que fait le code, commit par commit, dans l'ordre chronologique. Les commits `docs` sont omis.

## Sommaire

1. Socle de données
2. Prix réels et splits
3. Lecture des séries quotidiennes FRED
4. Moteur d'agrégation
5. API de timeline
6. Corrections après relecture

## 1. Socle de données

Ce groupe livre la base PostgreSQL, qui garde chaque version de chaque donnée, et la chaîne qui la remplit depuis
FRED. On peut alors demander « que savait-on à la date D ? ». À ouvrir : `db/migrations/`,
`backend/src/meridian/ingestion/service.py`, `backend/src/meridian/providers/fred.py`, `backend/src/meridian/sql/`.

### chore: scaffold backend project and throwaway postgres test fixture

Crée le projet Python (`pyproject.toml`, l'équivalent du `pom.xml`), `docker-compose.yml` et `tests/conftest.py`.
Les tests démarrent un PostgreSQL 16 jetable, appliquent les migrations, puis annulent la transaction après chaque
test. Technique : les **fixtures pytest**, fonctions dont un test reçoit le résultat en déclarant un paramètre du même
nom ; c'est de l'injection de dépendances, et la partie `yield ... rollback` joue le rôle d'un
`@BeforeEach`/`@AfterEach`.

### chore: use port 5433 for the dev database

La base de développement est exposée sur le port 5433 au lieu de 5432, dans `docker-compose.yml` et `.env.example`.

### feat: add core schema with append-only vintages

La première migration sépare `observations` (quoi : actif, métrique, source, période) de `observation_vintages`
(la valeur, sa date de publication, son numéro de révision) ; les prix ont leur propre table. Technique : la
**donnée bitemporelle**, qui porte à la fois la date mesurée et la date à laquelle on l'a sue, pour qu'une révision
s'ajoute sans écraser. Un trigger interdit les `UPDATE` sur les vintages (pas les `DELETE`), et
`unique nulls not distinct` empêche deux lignes identiques même quand `period_start` est `NULL`.

### feat: add unified observations view and seed reference data

La vue `v_observations` réunit par `union all` les vintages et les prix (un prix donne une ligne clôture et une ligne
volume), réputés publiés à la fin de leur jour en UTC. La migration suivante insère la source FRED, les métriques avec
leur méthode d'agrégation et les séries macro. Les lecteurs n'ont ainsi qu'une seule forme de données à interroger.

### feat: add domain models and provider protocol

`domain/models.py` définit des modèles Pydantic immuables, proches de `record` Java mais qui valident à la
construction (date avec fuseau obligatoire, `period_start <= period_end`) ; les montants sont des `Decimal`, comme
`BigDecimal`. `providers/base.py` définit `Provider` avec `Protocol`. Technique : le **typage structurel**, où une
classe respecte l'interface parce qu'elle en a les méthodes, sans écrire `implements`.

### feat: add postgres repositories with sql files

`repositories/ports.py` déclare les interfaces, `postgres.py` les implémente, et chaque requête vit dans un fichier
`.sql` chargé par `sql_loader.py`, sans ORM. À lire : `observation_get_or_create.sql`, un **CTE qui écrit**
(`with inserted as (insert ... on conflict do nothing returning ...)`) suivi d'un `union all` qui relit la ligne
existante. Cela donne un « get or create » en une seule instruction.

### feat: add strict and soft as-of queries

`sql/as_of.sql` renvoie, pour chaque période, la version connue à une date donnée ; le mode `soft` acceptait aussi les
vintages datés seulement par la collecte, en les signalant `date_approximate`. Technique : **`distinct on`**
(PostgreSQL), qui garde la première ligne de chaque groupe selon l'`order by`, là où il faudrait sinon un
`row_number()` filtré à 1. Cette première version du mode `soft` regardait dans le futur (corrigé plus bas).

### feat: add idempotent ingestion service with run tracking

`ingestion/service.py` enregistre les données d'un provider et trace chaque passage dans `ingestion_runs`. Technique :
l'**idempotence** (rejouer ne change rien), obtenue en ignorant une date de publication déjà vue ou, sans date
source, une valeur inchangée. Le lot est dans `conn.transaction()`, qui devient ici un savepoint : un échec annule les
données mais garde la ligne « failed ». Les repositories et l'horloge sont passés au constructeur, donc testables.

### feat: add FRED provider with vintage history

`providers/fred.py` lit les séries FRED page par page en demandant tout l'historique des révisions : le
`realtime_start` de FRED devient `published_at`, et la valeur `"."` (manquante) est ignorée. Les tests branchent
`httpx.MockTransport` dans le client, un faux serveur injecté qui évite tout appel réseau.

### fix: keep the FRED api key out of error messages

La clé voyage dans l'URL, que les exceptions `httpx` peuvent recopier dans leur message, puis dans les logs ou la base.
Le provider lève désormais une `FredError` qui ne cite que la série et le statut ; `raise ... from None` retire
l'exception d'origine de la trace.

### feat: wire ingestion service and add FRED ingestion command

`wiring.py` assemble le service (une **racine de composition**, ce que Spring ferait à ta place) et `ingest.py` offre
`python -m meridian.ingest US_GDP`. Le CLI fait `commit` même en cas d'échec, pour garder la trace du run. Un test de
bout en bout vérifie que la réponse sur le PIB change selon la date « as-of ».

### fix: soft as-of no longer returns vintages published after the date

Dans `as_of.sql`, une version `collected` plus récente que la date demandée pouvait l'emporter : c'est le
**look-ahead bias** (utiliser une information pas encore connue). L'`order by` préfère maintenant ce qui était connu,
et ne se rabat sur le plus ancien vintage `collected` que s'il n'y avait rien.

### fix: report missing environment variables in the ingest CLI and document exporting .env

Le CLI annonce la variable manquante et sort avec le code 2 au lieu d'une trace `KeyError`. Le README explique que
`dbmate` lit `.env` seul, mais que la commande Python exige de l'exporter avant.

### chore: harden get_or_create, non-finite values, compose port, diagram and import style

`get_or_create` lève une erreur explicite si la ligne n'est pas retrouvée, et `NormalizedRecord` refuse `NaN` et
l'infini, qu'un `Decimal` sait pourtant représenter. Le port PostgreSQL n'écoute plus que sur `127.0.0.1`, donc pas
sur le réseau local ; le reste est du diagramme et du style d'imports.

## 2. Prix réels et splits

Ce groupe charge deux ans de cours bruts et les splits d'actions et d'ETF américains depuis Massive, avec une trace de
toute correction. Deux commandes l'exposent : `meridian.market add` et `refresh`. À ouvrir :
`backend/src/meridian/prices/service.py`, `providers/massive.py`, `market.py` et la migration `20261215000001`.

### feat: add corporate actions and price audit tables

La migration crée `corporate_actions` (les splits) et deux tables d'historique, `price_revisions` et
`corporate_action_revisions`. Technique : l'**audit par trigger**, où la base recopie elle-même l'ancienne valeur lors
d'un `UPDATE` ou d'un `DELETE`, quel que soit le code qui écrit. `is distinct from`, une comparaison qui traite `NULL`
comme une valeur, évite d'auditer un changement qui n'en est pas un.

### feat: add price types and provider protocols

Ajoute `PriceRecord`, `CorporateAction` et `AssetInfo`, qui refusent une clôture négative ou nulle et un ratio non
fini. `Provider` devient `ObservationProvider`, à côté de `PriceProvider`, `CorporateActionProvider` et
`AssetDirectory`. Technique : la **ségrégation des interfaces** (le I de SOLID), pour qu'une source n'implémente que
ce qu'elle sait fournir.

### feat: add price and corporate action repositories

Les upserts (`on conflict do update ... where is distinct from`) ne réécrivent une ligne que si elle change, et
`returning (xmax = 0)`, une astuce propre à PostgreSQL, distingue insertion et mise à jour. `run_finish.sql` passe de
`now()` à `clock_timestamp()` : `now()` est figé au début de la transaction, la durée d'un run était donc fausse.

### feat: add Massive provider for prices, splits and asset lookup

`providers/massive.py` implémente les trois interfaces : fiche de l'actif, barres quotidiennes non ajustées et splits.
La clé passe en en-tête, les redirections et les pages suivantes vers un autre hôte sont refusées, un 429 est réessayé
trois fois et les nombres JSON sont lus en `Decimal` (`parse_float`). L'attente `sleep` est injectée : les tests du
*retry* ne dorment pas.

### fix: reject a next page without results from Massive

Une page suivante sans `results` lève maintenant une erreur au lieu de finir la lecture. Une liste de splits tronquée
aurait fait supprimer par la synchronisation les splits absents.

### feat: add price service with split synchronisation

`PriceService` télécharge tout d'abord, puis écrit dans une transaction par action (création de l'actif comprise),
donc un échec ne laisse rien à moitié. Les prix disparus sont conservés, les splits absents de la réponse supprimés,
sauf si la réponse est vide : on ne détruit pas sur un silence. Dans `refresh`, l'échec d'un titre devient un
`SyncFailure` sans arrêter les autres.

### feat: add market commands to add and refresh stocks

`market.py` expose `add` et `refresh`, avec les codes de sortie 0, 1 ou 2, et `wiring.py` assemble le `PriceService`.
La connexion est en **autocommit** pour que chaque titre soit durable dès que sa propre transaction se termine, et une
erreur de connexion n'affiche que son type, car le message pourrait contenir le mot de passe de l'URL.

### fix: date Massive bars by the UTC date of their timestamp

La date de séance vient maintenant de la date UTC de l'horodatage, et non de celle de New York. Certaines barres sont
estampillées à 02:00 UTC, soit encore la veille à New York, et auraient été datées un jour trop tôt. Leçon : la
convention d'horodatage d'une source se vérifie sur ses données.

### fix: reject inconsistent bars, splits and endless paging

Le service refuse une barre datée d'un week-end ou antérieure à la période demandée ; le provider refuse deux splits à
la même date, un split d'un autre ticker et plus de 100 pages. Principe : valider à la frontière et échouer
bruyamment plutôt que stocker une donnée douteuse.

## 3. Lecture des séries quotidiennes FRED

Un seul commit, qui rend lisibles les séries quotidiennes comme le taux à 10 ans (`DGS10`). À ouvrir :
`backend/src/meridian/providers/fred.py`.

### fix: read daily FRED series in vintage windows

FRED refuse une requête couvrant plus de 2000 dates de révision, et `DGS10` en a plus de 5000. Le provider récupère la
liste de ces dates puis lit l'historique par **fenêtres** dont les voisines partagent une date ; FRED ramenant les
publications anciennes au début d'une fenêtre, celles datées de ce début sont ignorées (sauf dans la première), pour
ne pas inventer de publications. La pagination est factorisée dans `_pages`, un générateur (`yield`) qui produit les
éléments à la demande, un peu comme un `Stream` Java paresseux.

## 4. Moteur d'agrégation

Ce groupe calcule la matrice : une colonne par période (jour à année), huit lignes (quatre tirées des prix, quatre de
macro), le tout calculé à la demande en SQL et affiché en ligne de commande. À ouvrir : la migration
`20261216000002_create_matrix_base.sql`, `backend/src/meridian/sql/matrix/` et `timeline/service.py`.

### feat: add the unadjusted consumer price index

Ajoute la série FRED `CPIAUCNS` (inflation non désaisonnalisée), sous l'actif `US_CPI_NSA`, avec la métrique `CPI`
existante. C'est elle qui sert à la ligne d'inflation sur un an.

### feat: add the shared SQL base of the matrix

Trois fonctions SQL : `adjusted_prices` corrige les cours et volumes des splits déjà exécutés, `latest_values` garde la
dernière révision de chaque observation, `matrix_periods` découpe les colonnes et marque les périodes incomplètes.
Techniques : **`cross join lateral`**, une sous-requête évaluée pour chaque ligne et qui peut utiliser ses colonnes
(comme une boucle imbriquée), et un **agrégat personnalisé** `product`, un `sum` qui multiplie les ratios.

### feat: compute the price rows of the matrix

Quatre requêtes : clôture, rendement, écart au S&P 500 (via `SPY`, en points) et volume. Un `left join lateral ...
limit 1` va chercher la dernière clôture *avant* la période, même après des jours sans séance ; la première colonne
reste donc vide au lieu d'être fausse. L'écart compare les deux titres sur exactement les mêmes séances.

### feat: compute the macro rows of the matrix

Chaque série a sa méthode : moyenne pour le taux de la Fed, dernière valeur pour le 10 ans et le chômage, variation
sur un an du même mois pour l'inflation. Les séries mensuelles restent vides en vue jour ou semaine plutôt que d'être
étalées artificiellement. Ces lignes lisent la dernière révision connue, pas une vue « as-of ».

### feat: show the timeline matrix of a stock

`timeline/service.py` (`build_matrix`) exécute les huit requêtes, aligne les valeurs sur les périodes et produit des
avertissements (benchmark ou série manquante) ; `matrix.py` les affiche en tableau, avec `*` pour une période
partielle. La liste `ROWS` décrit les lignes en un seul endroit : la clé donne aussi le nom du fichier SQL.

### fix: warn when a macro series stops before a finished period

L'avertissement ne signalait qu'une série totalement vide ; il signale aussi une série qui s'arrête avant la fin de la
dernière période terminée. La série quotidienne a quatre jours de tolérance (week-ends et fériés).

### style: wrap a long line in the inflation query

Retour à la ligne dans `inflation.sql`, sans changement de comportement.

## 5. API de timeline

Ce groupe ajoute le résumé d'une plage de dates et expose le tout en HTTP avec FastAPI : liste des actifs, matrice et
résumé, avec un contrat OpenAPI versionné. À ouvrir : `backend/src/meridian/api/`, `timeline/summary.py`,
`sql/summary/` et `docs/api/openapi.json`.

### refactor: share the partial period rule and give rows a unit

La règle « période incomplète » devient la fonction SQL `period_is_partial`, utilisée par les colonnes de la matrice
(puis par le résumé), via une nouvelle migration avec `create or replace` plutôt que la modification de l'ancienne.
Chaque ligne reçoit une unité, et un ticker sans cours donne une erreur qui indique la commande à lancer.

### feat: summarise a range of the timeline

`build_summary` calcule, pour une plage, le rendement du titre, celui du S&P 500, leur écart, et la valeur de chaque
indicateur macro avant et à la fin de la plage. Les requêtes sont dans `sql/summary/` ; `price.sql` enchaîne des
**CTE** (`with`, des sous-requêtes nommées qui rendent le SQL lisible étape par étape).

### feat: serve the timeline over HTTP

`api/app.py` définit trois routes `GET`, `schemas.py` leurs formats de sortie, et `__main__.py` sert en local seulement
(`127.0.0.1`). `Depends` fournit la connexion et la date du jour, et les tests les remplacent par
`dependency_overrides` : c'est de l'injection de dépendances, proche d'un `@MockBean`. Des `exception_handler` (cousins
de `@ControllerAdvice`) traduisent les erreurs, et un **test de contrat** compare l'OpenAPI généré au fichier commité.

### fix: report stale series on a range that is still running

Si la plage finit dans le futur, aucune série en retard n'était signalée. La fraîcheur se juge maintenant jusqu'à la
date la plus ancienne entre la fin de la plage et hier.

### perf: read each macro series once per row query

`with series as materialized` oblige PostgreSQL à calculer la série une seule fois au lieu de la recalculer pour chaque
colonne (**CTE matérialisé** ; c'est un résultat temporaire propre à la requête, pas un cache en base). Le message du
commit donne la mesure : de 13 s à 0,4 s pour 501 jours.

## 6. Corrections après relecture

Les derniers commits durcissent le contrat de l'API, l'affichage et la configuration du projet. À ouvrir :
`backend/src/meridian/api/app.py`, `api/schemas.py`, `matrix.py` et `pyproject.toml`.

### fix: type the API contract, keep errors as JSON and require plain dates

Les valeurs permises (unités, granularités, types d'actif) deviennent des `Literal`, donc des `enum` dans OpenAPI,
utiles pour générer des types côté Angular. Les dates doivent s'écrire `AAAA-MM-JJ` (Pydantic lisait un nombre comme
des secondes depuis 1970), toute erreur imprévue renvoie un 500 en JSON sans détail interne, et chaque route annonce
ses propres codes d'erreur.

### fix: round half up and explain a missing migration

La ligne de commande arrondit avec `ROUND_HALF_UP` (le `RoundingMode.HALF_UP` de `BigDecimal`) et n'affiche plus
`-0.00`. Si une table ou une fonction SQL manque, elle demande de lancer `dbmate up`.

### build: pin the FastAPI minor version

FastAPI est limité à `0.168.x` : une mise à jour mineure ne peut plus changer silencieusement le comportement ou le
contrat généré. Un filtre pytest masque aussi un avertissement du client de test de Starlette.

### chore: ignore macOS metadata files

Ajoute `.DS_Store` au `.gitignore`.
