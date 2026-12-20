# Fondamentaux US via SEC EDGAR, lot 1

_2026-12-20 · statut : brouillon · ticket #13_

## Intention

Regarder un cours et voir, dans la même colonne, ce que l'entreprise avait publié et que le marché savait à ce moment :
revenu, résultat, flux de trésorerie. Chaque chiffre porte la date où il est devenu public, jamais celle de la période
qu'il décrit. Faits descriptifs uniquement, aucun conseil.

## Objectifs

- Charger depuis SEC EDGAR, pour les actions US suivies, six chiffres publiés : revenu, résultat net, résultat par
  action dilué, résultat d'exploitation, flux de trésorerie d'exploitation, investissements (capex).
- En déduire à la lecture : le trimestre seul, la variation sur un an (YoY), le cumul sur 12 mois (TTM), la marge
  d'exploitation et le free cash flow.
- Afficher dans la matrice, à chaque colonne, le dernier chiffre connu à la fin de cette colonne, en distinguant le
  chiffre nouveau du chiffre reporté, avec sa période fiscale.

## Hors périmètre

Bilan (trésorerie, dette), P/E et autres ratios de valorisation, estimations et surprises, chiffres non-GAAP,
segments, banques et assurances, actions européennes (sous-projet à part, voir plus bas), suivi des vraies
révisions d'anciens chiffres, calendrier fiscal commun entre sociétés, interpolation entre deux publications.

## Ce que EDGAR renvoie vraiment

Constaté par appels réels (NFLX, Apple, puis 32 sociétés, grandes, moyennes et petites capitalisations) :

- **Une période = un fait** `{start, end, val, filed, form}`. Les 10-Q donnent le trimestre (~90 jours) et le cumul
  depuis le début d'exercice (~180, ~270 jours) ; le 10-K donne l'année (~364 jours). **Le trimestre 4 n'est jamais
  publié seul** (NFLX 2025 : 45 183,04 − 33 132,27 = 12 050,77 M$).
- **Les comparatifs reviennent** un an plus tard avec une nouvelle date `filed` et la même valeur.
- **Le split change la valeur par action** dans ces comparatifs : T1 2025 de NFLX à 6,61 $ (avril 2025), redonné à
  0,66 $ (avril 2026, après le split 10 pour 1). Ce n'est pas une révision.
- **Un même chiffre porte plusieurs noms** selon la société et l'époque : le revenu d'Apple est sous
  `SalesRevenueNet` jusqu'en 2018, puis sous `RevenueFromContractWithCustomerExcludingAssessedTax`.
- **Couverture** : sur 32 sociétés, 27 ont les six chiffres avec la liste de concepts retenue. Les autres n'ont pas de
  ligne « résultat d'exploitation » (XOM, PFE, BBW), n'ont pas d'investissements récents (NVAX) ou sont des banques
  (JPM). Aucun nom de concept ne comble ces cas : la donnée n'existe pas.
- **Dépôt ≠ communiqué** : pour NFLX, le dépôt officiel suit le communiqué de résultats de 1 à 3 jours.

## Approches retenues

| Décision | Retenu | Écarté | Raison |
|---|---|---|---|
| Versions et révisions | **A.** première valeur publiée par période, comparatifs ignorés | B. toutes les valeurs différentes | colle à « ce que le marché savait » ; B confondrait split et révision |
| Dérivés (T4, TTM, YoY) | **calcul à la lecture, en SQL** | calcul à l'ingestion, stocké | même logique que le split (D16) et D21 ; pas de valeur dérivée à resynchroniser |
| Présentation | **A. dernier connu** à la fin de la colonne | B. période couverte, C. mois de publication | B montre le futur, C laisse des colonnes vides |
| Identifiant | **table `asset_identifiers`** | colonne `cik` sur `assets` | le type d'identifiant dépend de la source (CIK, ISIN, LEI) ; `assets` reste stable |
| Concepts XBRL | **constante dans le code**, règle « par période » | table en base | connaissance propre à EDGAR, rarement modifiée |
| Fournisseur | **client HTTP + fonction de normalisation pure** | une seule classe ; tri dans le service | la logique délicate se teste sur des réponses réelles sans réseau |

Raisons de l'utilisateur : le split porte déjà l'information pour recalculer, donc inutile de stocker deux valeurs ;
l'identifiant dépend de la source, donc pas dans `assets` ; les dérivés se calculent comme le split.

## Architecture

```mermaid
flowchart TD
  SEC[(SEC EDGAR)] --> CL[EdgarClient : HTTP, en-tête SEC_USER_AGENT]
  CL --> N[normalize : concepts par période, première publication]
  N --> P[EdgarProvider, ObservationProvider]
  P --> IS[IngestionService, inchangé]
  IS --> DB[(observations + observation_vintages)]
  ID[(asset_identifiers : cik)] --> CL
  DB --> F[fonctions SQL : faits connus à une date]
  CA[(corporate_actions)] --> F
  F --> Q[une requête par ligne]
  Q --> M[service matrice] --> API[API] --> UI[écran]
```

```mermaid
erDiagram
  assets ||--o{ asset_identifiers : "identifié par"
  assets ||--o{ observations : "a"
  metrics ||--o{ observations : "mesure"
  observations ||--|{ observation_vintages : "versions"
  assets ||--o| asset_fiscal_calendar : "exercice"
  asset_identifiers { int asset_id text scheme text value }
  asset_fiscal_calendar { int asset_id char4 fiscal_year_end }
  observations { date period_start date period_end }
  observation_vintages { numeric value timestamptz published_at }
```

## Stockage

- **Faits tels que publiés** dans `observations` / `observation_vintages` : une observation par
  `(action, métrique, début, fin)`, **une seule version** (la première publication). Le cumul 6 mois, le cumul 9 mois
  et l'année sont des observations comme les autres, distinguées par leur durée.
- `published_at` = date de dépôt (`filed`), à minuit UTC, `published_at_source = 'source'`.
- **Six métriques** ajoutées au seed : `REVENUE`, `NET_INCOME`, `EPS_DILUTED`, `OPERATING_INCOME`, `OPERATING_CASH`,
  `CAPEX` (nature `flow`). Méthode d'agrégation : une valeur « dernier publié » qui n'existe pas encore, à ajouter à
  la contrainte si elle l'exige.
- **`asset_identifiers(asset_id, scheme, value)`**, clé `(asset_id, scheme)` : `scheme = 'cik'` pour ce lot.
- **`asset_fiscal_calendar(asset_id, fiscal_year_end)`** (`MMDD`, lu dans `submissions`) : pour nommer les périodes
  fiscales. Table à part, pour ne pas toucher `assets` (appel du constructeur).
- Source `sec_edgar` ajoutée à `sources`.

## Ingestion

`python -m meridian.ingest_edgar TICKER`, commande à part (`meridian.ingest` est propre à FRED).

1. Lire le CIK dans `asset_identifiers`. Absent : le chercher dans `company_tickers.json` de la SEC et le ranger.
2. Appeler `companyfacts` (un appel par société). Lire aussi `fiscalYearEnd` dans `submissions`.
3. `normalize(facts) -> list[NormalizedRecord]`, **fonction pure** :
   - garder les faits de durée trimestre (80 à 100 jours), semestre, neuf mois ou année (350 à 380 jours) ; écarter
     le reste ; formulaires `10-K` et `10-Q` seulement ;
   - par métrique, une **liste de concepts par priorité** (constante) ; **pour chaque période**, garder le fait au
     **`filed` le plus ancien, tous concepts de la liste confondus**. La priorité ne sert qu'à départager deux faits
     déposés le même jour. Sinon un trimestre d'Apple publié en 2018 sous l'ancien nom, puis redonné en 2019 sous le
     nouveau, apparaîtrait un an trop tard ;
   - le concept retenu peut changer d'une période à l'autre (Apple) : le mélange dans une même soustraction (T4,
     TTM) est accepté, les périmètres des deux noms étant équivalents pour ces métriques ; à surveiller sur
     l'échantillon de 32 sociétés ;
   - lister les métriques sans aucun fait dans le compte rendu (`REVENUE absent pour XOM`).
4. `IngestionService` range le résultat, sans modification. **Rejouable** : une date de publication déjà stockée est
   ignorée, et le tri étant déterministe, EDGAR redonne la même première publication. Risque accepté : si on change la
   liste de concepts et qu'une autre date devient la première, une seconde version apparaîtrait ; on supprime alors
   les observations de la société avant de recharger (pas de commande dédiée au lot 1).

Limites : SEC_USER_AGENT obligatoire (variable d'environnement, ajoutée en valeur factice à `.env.example`), 10
requêtes par seconde au plus (on en fait deux par société). Concepts de départ :

```
REVENUE            RevenueFromContractWithCustomerExcludingAssessedTax,
                   RevenueFromContractWithCustomerIncludingAssessedTax, Revenues, SalesRevenueNet
NET_INCOME         NetIncomeLoss, ProfitLoss
EPS_DILUTED        EarningsPerShareDiluted
OPERATING_INCOME   OperatingIncomeLoss
OPERATING_CASH     NetCashProvidedByUsedInOperatingActivities
CAPEX              PaymentsToAcquirePropertyPlantAndEquipment, PaymentsToAcquireProductiveAssets
```

## Lecture : règles de calcul

Tout se calcule **à une date `as_of` = fin de la colonne**, avec les seuls faits dont `published_at <= as_of`.

- **Trimestre seul** : le fait de ~90 jours s'il existe ; sinon cumul de fin de trimestre moins cumul du trimestre
  précédent de l'exercice. Le T4 est donc `année − cumul 9 mois`, daté du dépôt du 10-K.
- **TTM** : `dernière année + cumul de l'exercice en cours − même cumul un an plus tôt`. Aucun T4 nécessaire.
- **YoY** : trimestre divisé par le même trimestre un an plus tôt, moins 1, en pourcentage. Vide si la base est ≤ 0.
  Écart de dates toléré : 7 jours (exercices de 52 ou 53 semaines).
- **Marge d'exploitation** : résultat d'exploitation TTM divisé par revenu TTM. **Free cash flow** : flux
  d'exploitation moins investissements (investissements stockés positifs, tels que publiés).
- **Résultat par action** : non additif, donc **pas de T4 seul**. Après le 10-K, la ligne trimestrielle continue
  d'afficher le T3 comme valeur reportée (étiquette « T3 2025 », en gris), jusqu'au 10-Q suivant ; même règle pour son
  YoY. Le TTM suit la formule ci-dessus et reste une approximation (le nombre d'actions varie). Appel du
  constructeur, à confirmer à l'écran.
- **Ajustement des splits** (résultat par action seulement) : valeur divisée par le produit des `ratio` des splits
  avec `published_at < ex_date <= today`, **comme les cours** (D16, D21 : la matrice affiche tout dans les actions
  d'aujourd'hui, le choix des faits seul dépend de `as_of`). Ainsi le BPA et le cours d'une même colonne sont dans la
  même unité. Commutatif, plusieurs splits composent par multiplication, un regroupement
  d'actions (ratio < 1) se traite pareil. **On compare à la date de publication, pas à la fin de période** : un
  chiffre déposé après le split est déjà exprimé en nouvelles actions et ne doit pas être divisé deux fois
  (correction de ce qui avait été proposé en discussion).
- **Nom de la période** : exercice et trimestre fiscaux depuis la fin de période et `fiscal_year_end` (« T4 2025 »).
  Apple : exercice clos fin septembre, son T1 couvre octobre à décembre.

## Lignes de la matrice et API

Groupe « Fondamentaux », 22 lignes : pour chacune de `revenue`, `net_income`, `eps_diluted`, `operating_income`,
`operating_cash_flow`, `capex`, `free_cash_flow` : valeur du dernier trimestre, `_yoy`, `_ttm` ; plus
`operating_margin_ttm`. Chaque ligne a son fichier SQL (D21), sur des fonctions communes (faits connus à une date,
trimestre dérivé, ajustement des splits). Le repli des lignes à l'écran est décidé à la livraison 2.

Dès la livraison 1, chaque ligne renvoie `(period_start, value, fiscal_label, published_at, is_new)`, pour ne pas
réécrire les 22 fichiers ensuite. Une ligne dérivée de plusieurs faits (TTM, YoY, marge, free cash flow) porte la date
et l'étiquette du **fait le plus récent** qu'elle utilise. La CLI marque d'un `*` la valeur nouvelle.

Le groupe « Fondamentaux » n'apparaît que pour une action qui a des faits en base (ETF et actifs sans CIK : groupe
absent, pas de lignes vides). Le panneau « Period detail » ne reprend pas ces chiffres au lot 1.

L'API ajoute, **sans casser l'existant**, un champ optionnel `marks` à `RowOut`, de même longueur que `values` :
`{label, published_in_column, published_at}` ou `null`. Il porte la période fiscale, le gras de la valeur nouvelle et
l'âge de la valeur reportée. Unités : `usd` (affichage en millions comme le volume), `percent`.

## Affichage

- Valeur **nouvelle** (publiée dans la colonne) en gras avec un trait vertical ; valeur **reportée** en gris ;
  période fiscale en étiquette (« T4 2025 ») ; âge en infobulle (« publié il y a 47 jours »).
- En jour, semaine et mois la valeur se répète entre deux publications : c'est voulu, le saut est l'information.
- Mention visible : la date est celle du **dépôt officiel** ; le communiqué précède en général de 1 à 3 jours.
- Société sans la métrique : cellule vide et avertissement « non publié par cette société ».

## Découpage

- **Livraison 1** : ingestion EDGAR, migrations, fonctions et lignes SQL, `python -m meridian.matrix`.
- **Livraison 2** : API (`marks`) et écran. Chacune a son plan.

## Vérification

- Fonction `normalize` sur réponses réelles enregistrées (extraits) : NFLX (comparatifs dédupliqués, T1 2025 à 6,61),
  Apple (changement de concept, exercice clos fin septembre), un cas sans résultat d'exploitation.
- NFLX : colonne de décembre 2025 = T3 (11 510,31 M$, publié le 2025-10-22) ; colonne de janvier 2026 = T4
  (12 050,77 M$, publié le 2026-01-23) ; **aucune colonne antérieure au dépôt ne montre le trimestre** ; T1 2025
  à 0,66 $ après ajustement. Apple : T4 de l'exercice 2025 = 478 834 − 364 357 = 114 477 M$.
- Chiffres d'un trimestre récent de NFLX comparés au communiqué de résultats.
- Deux splits consécutifs (donnée de test) : facteur = produit. Rejeu de l'ingestion : aucune ligne ajoutée.

## Ouvert, à ne pas oublier

- Vraies révisions d'anciens chiffres : non suivies (limite de la décision A).
- Chiffres déposés en `10-K/A` ou `10-Q/A` : ignorés au lot 1.
- Actions européennes : ESEF (`filings.xbrl.org`) donne un rapport annuel par an depuis ~2021, avec le LEI comme
  identifiant et une taxonomie IFRS. À traiter en sous-projet, après avoir réglé l'identité d'une action (ticker +
  place de cotation) et le cours unique par jour et par action.
- Tickers disparus ou rebaptisés : absents du fichier de la SEC, non couverts.
