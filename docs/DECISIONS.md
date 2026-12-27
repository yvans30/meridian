# Journal des décisions

Une entrée par décision structurante, avec le contexte et la raison. Ajoute une entrée à chaque nouvelle décision. Si une décision est révisée, ne la supprime pas : marque-la **remplacée** et renvoie vers la nouvelle.

Format : **contexte → décision → raison → compromis acceptés**.

---

## D1 — Portée : pour soi d'abord, frontières propres pour la suite
_2026-10-12 · statut : active_

- **Contexte :** produit destiné à l'utilisateur seul, avec la possibilité de l'ouvrir à d'autres.
- **Décision :** construire d'abord pour un seul utilisateur, mais poser des frontières nettes (interface `Provider`, API séparée du front).
- **Raison :** évite d'exiger tout de suite des licences de données, de l'authentification et du multi-utilisateur, sans interdire de les ajouter.
- **Compromis :** quelques refactorings probables à l'ouverture (authentification, quotas, licences).

## D2 — La technologie se choisit sur le besoin
_2026-10-12 · statut : active_

- **Contexte :** l'utilisateur est développeur Java/Angular mais veut choisir selon le besoin.
- **Décision :** PostgreSQL au centre, Python (ingestion + FastAPI) pour les données, Angular pour le front.
- **Raison :**
  - le besoin est analytique (agrégations temporelles, requêtes « as-of ») : une base relationnelle solide convient ;
  - Python a l'écosystème le plus mûr pour l'ingestion de données financières ;
  - Angular est un **départage assumé** : aucun critère technique ne tranchait entre Angular et React pour une grille virtualisée.
- **Compromis :** deux langages côté projet (Python et TypeScript). Java n'est pas retenu, car rien dans le besoin ne l'exige.
- **À valider :** dans la spec du sous-projet 1. La proposition peut encore être renversée.

## D3 — Sources de données : gratuit d'abord, derrière une interface `Provider`
_2026-10-12 · statut : active_

- **Contexte :** les fondamentaux et surtout les estimations EPS sont en général payants. Les sources gratuites pressenties sont SEC EDGAR (fondamentaux avec la vraie date de dépôt) et FRED/ALFRED (macro avec historique des révisions). **À vérifier avant de s'y fier.**
- **Décision :** commencer avec des sources gratuites, toutes accessibles via une interface `Provider`.
- **Raison :** cohérent avec D1, et permet de brancher un fournisseur payant plus tard sans toucher au reste.
- **Compromis :** pas d'estimations EPS au départ, donc pas de « surprise » (actual vs estimate). Les prix gratuits fiables sont limités, et les sources non officielles ont des conditions d'usage floues.

## D4 — Agrégation à la volée en SQL, matérialisation sur mesure
_2026-10-12 · statut : active, sauf « une fonction par méthode d'agrégation », remplacé par D21_

- **Contexte :** transformer des observations brutes (prix quotidiens, EPS trimestriel, CPI mensuel) en colonnes par granularité, avec une règle par métrique (`COMPOUND`, `END_OF_PERIOD`, `SUM`, `AVERAGE`, `LAST`).
- **Décision :** calculer à la demande avec des fonctions et vues SQL (une fonction par méthode d'agrégation). Ne matérialiser une granularité (vues matérialisées, TimescaleDB) que si une mesure de performance le justifie.
- **Alternatives écartées :** (1) pré-calcul à l'ingestion de tables de rollup : trop de complexité d'invalidation et de point-in-time pour un gain non prouvé ; (2) tout à la volée sans voie de sortie : gardée en partie, avec l'option de matérialiser ensuite.
- **Raison :** une seule source de vérité, révisions de données sans invalidation, mode « que savait-on à telle date » naturel via un filtre sur `published_at`. Volume visé (dizaines de millions de lignes) modeste pour PostgreSQL bien indexé.
- **Compromis :** requêtes SQL plus délicates ; risque de lenteur en Day sur de longues périodes ou en comparaison de nombreux actifs. À mesurer, pas à deviner.

## D5 — Modèle bitemporel
_2026-10-12 · statut : active (issue de la spec de départ)_

- **Décision :** chaque observation porte la date de mesure (`period_start`/`period_end`) ET la date de publication (`published_at`), avec un versionnage des révisions (vintages), pour répondre à « quelle information était disponible à cette date ? » sans biais de look-ahead.
- **Détail :** voir `docs/reference/financial-timeline-research.md` §6.2 à 6.4 et §6.18. Distinguer métriques *stock* et *flow* (§6.8), et période calendaire et fiscale (§6.14).

## D6 — Découpage en quatre sous-projets
_2026-10-12 · statut : active_

- **Décision :** (1) socle de données, (2) moteur d'agrégation, (3) API de timeline, (4) front matrice. Détail dans `docs/ROADMAP.md`.
- **Raison :** commencer par la partie la plus risquée et la plus instructive (bitemporel + agrégation) et la valider avant de construire de l'UI.

## D7 — Une seule table `observations` pour toutes les familles de métriques
_2026-10-12 · statut : active_

- **Contexte :** prix, fondamentaux et macro ont des formes différentes (instantané, période, révisions).
- **Décision :** une table `observations` unique, qualifiée par `assets` et `metrics`. Pas de table par famille.
- **Raison (utilisateur) :** une table par famille crée une sur-granularité inutile pour ce produit. Les tables `assets` et `metrics` portent déjà la distinction.
- **Compromis :** colonnes de période et de publication nullables selon la famille. Le volume des prix quotidiens domine la table : prévoir un index adapté, et le partitionnement si une mesure le justifie.
- **Précision (D8) :** D7 vaut pour les fondamentaux et le macro. Les prix bruts quotidiens en sont exclus, voir D8.

## D8 — Prix bruts dans une table `prices` à part, exposés par une vue unifiée
_2026-10-13 · statut : active_

- **Contexte :** les prix quotidiens sont très nombreux (≈ 25 M de lignes pour 5 000 actifs sur 20 ans) et jamais révisés une fois la séance clôturée. Le modèle `observations` + `observation_vintages` double leurs lignes pour une machinerie de révision dont ils n'ont pas besoin.
- **Décision :** table étroite `prices(asset_id, trade_date, source_id, close, volume)`, clé primaire `(asset_id, trade_date)`. Une vue `v_observations` unifie `prices` et `observations` + vintages (`UNION ALL`) pour que le moteur d'agrégation n'ait qu'un chemin de lecture. Dans la vue, `published_at` d'un prix = heure de clôture du marché et `revision_number` = 0.
- **Alternatives écartées :** (A) modèle uniforme avec 2 lignes par prix : plus simple mais deux fois plus de lignes ; (C) ligne « pointeur » dans `observations` par prix : même volume que A sans en avoir l'avantage, et deux tables à garder synchronisées.
- **Raison :** critère de séparation = volume élevé + jamais révisé (prix bruts) contre volume faible + révisable (fondamentaux, macro). Évoluer d'un jour à l'autre n'est pas être révisé : un nouveau jour est une nouvelle observation.
- **Compromis :** une vue à maintenir et à tester ; il faut vérifier que le planificateur pousse les filtres dans chaque branche du `UNION ALL`. **Condition :** ne vaut que pour le prix **brut**. Un prix ajusté (splits, dividendes) est révisé et ne rentre pas dans `prices`.
- **Question ouverte :** brut ou ajusté pour l'ajustement splits/dividendes (calculé à la volée depuis des événements) : à trancher dans le sous-projet 2. Seuil de revue : si une requête de lecture des prix devient trop lente, réexaminer.

## D9 — Les métriques dérivées sont des fonctions SQL, derrière un registre
_2026-10-13 · statut : amendée par D21_

- **Contexte :** une métrique dérivée a une définition (rendement mensuel, croissance du revenue…). Elle peut vivre en SQL, en donnée interprétée (colonne `formula`) ou dans le code Python de l'API.
- **Décision :** une fonction SQL par métrique dérivée, versionnée dans les migrations. Le moteur les appelle via un registre « code de métrique → calculateur », pas en dur.
- **Alternatives écartées :** formule en base interprétée à l'exécution (parseur à écrire, risque d'injection : à reconsidérer seulement pour les métriques créées par les utilisateurs) ; calcul dans le code Python de l'API (rapatrie les lignes brutes, casse la source de vérité unique de D4).
- **Raison :** les calculs sont simples et stables, et le calcul reste là où sont les données (pas de sérialisation des lignes brutes). Le gain de performance est faible sur une requête simple et augmente avec la période et le nombre d'actifs : à mesurer, pas à présumer.
- **Évolution prévue :** le registre permettra un calculateur Python pour les calculs numériques ou itératifs (options, volatilité implicite) le jour où ils seront nécessaires. Non construit maintenant, hors périmètre du MVP.

## D10 — Ingestion idempotente, date de publication qualifiée, pas de file de retry
_2026-10-13 · statut : active_

- **Contexte :** une source peut être indisponible (temporaire) ou ne jamais fournir la date de publication d'une valeur (structurel). Les providers traduisent une source en données normalisées `(asset, metric, period_start, period_end, value, published_at)` et ne touchent jamais la base. L'ingestion est un composant séparé qui écrit.
- **Décision :**
  - l'ingestion est **idempotente** : on compare la valeur reçue au dernier vintage et on n'insère un nouveau vintage que si elle diffère ;
  - `published_at` vient de la source quand elle le fournit (FRED/ALFRED, EDGAR), sinon c'est la date de collecte ;
  - chaque vintage porte `published_at_source` (`source` | `collected`) ;
  - le mode as-of **strict** ignore les vintages `collected` antérieurs à leur date de collecte (la donnée est inconnue à cette date, pas fausse) ; le mode **souple** = le résultat strict ; une observation sans aucun vintage connu à D retombe sur son plus ancien vintage `collected`, signalé `date_approximate` ;
  - une table `ingestion_runs` (source, périmètre, statut, erreur, horodatage) trace les passages ;
  - **pas de file de retry** : réessayer = relancer le même job (cron ou manuel).
- **Alternatives écartées :** comparaison seule (fausse la précision as-of) ; file d'attente avec backoff (over-engineering pour un utilisateur) ; table de règles par métrique (spéculatif tant que les sources donnent des dates exactes).
- **Raison :** le comportement dépend de l'usage de la donnée (afficher vs as-of strict), pas de la métrique. L'idempotence rend le retry trivial.
- **Compromis :** une colonne de plus à maintenir sur les vintages ; il faudra tester les deux modes as-of.

## D11 — Tests SQL sur un vrai PostgreSQL jetable
_2026-10-16 · statut : active_

- **Contexte :** le cœur du produit est en SQL (fonctions, vue `v_observations`, as-of). Il faut le tester sur une base fidèle à la production.
- **Décision :** les tests de la couche SQL s'exécutent sur un PostgreSQL réel dans un conteneur jetable. Un seul conteneur par session de tests, isolation par test via une transaction annulée à la fin. Providers testés avec des réponses HTTP enregistrées (sans réseau), ingestion testée sur la base réelle.
- **Alternatives écartées :** SQLite en mémoire (pas de fonctions stockées, dialecte et planificateur différents : un test vert ne prouve rien pour PostgreSQL) ; base de dev partagée (tests qui se polluent et dépendent de l'état laissé).
- **Raison (utilisateur) :** iso-production quand c'est possible.
- **Compromis :** dépendance à Docker pour lancer les tests, et quelques secondes de démarrage par session. Docker est de toute façon requis en développement.
- **Note :** la recommandation initiale de l'assistant (SQLite) était un piège pédagogique volontaire (voir `CLAUDE.md`, règle 3). L'utilisateur l'a écartée pour une bonne raison.

## D12 — Modèle de domaine + repositories, accès par psycopg 3 et fichiers SQL (pas d'ORM)
_2026-10-16 · statut : active_

- **Contexte :** la logique d'agrégation vit en SQL (D4, D9). Le Python porte l'ingestion (idempotence, révisions, qualité de date) et une API mince.
- **Décision :** un modèle de domaine Python (types validés par Pydantic) derrière des interfaces de repository. Les repositories sont implémentés avec psycopg 3 et des fichiers SQL versionnés. Pas d'ORM. Côté écriture : modèle de domaine. Côté lecture (timeline) : fonctions SQL et vue, sans objets de domaine.
- **Alternatives écartées :** ORM complet (cache le SQL alors que le produit en est fait, coût par objet sur l'ingestion en masse) ; SQLAlchemy Core (s'écrit mal pour les fonctions et les requêtes as-of).
- **Raison :** DDD n'implique pas un ORM. Les interfaces de repository gardent le cœur métier découplé de la persistance, donc le choix reste réversible. Les fonctions SQL ne seraient de toute façon pas portables d'un système à l'autre.
- **Compromis :** plus de code de conversion à la main (lignes ↔ objets de domaine). La performance d'ingestion n'est pas mesurée : à chiffrer (executemany contre COPY) si le volume pose problème.

## D13 — Migrations avec dbmate
_2026-10-16 · statut : active_

- **Contexte :** le schéma, la vue `v_observations` et les fonctions SQL (D9) sont du SQL pur, sans ORM (D12).
- **Décision :** dbmate (binaire unique, migrations en fichiers SQL pur).
- **Alternatives écartées :** Flyway (demande la JVM ou son image Docker dans un projet Python ; choix de familiarité, pas de besoin) ; Alembic (pensé pour SQLAlchemy, le SQL brut n'est pas son usage naturel).
- **Raison (utilisateur) :** cohérent avec D12.
- **Compromis :** outil moins répandu qu'Alembic ou Flyway, avec moins de ressources en ligne.

## D14 — Le sous-projet 2 est coupé en 2a (prix réels) puis 2b (moteur d'agrégation)
_2026-12-15 · statut : active (précise D6)_

- **Décision :** 2a ingère les cours bruts et les splits réels, 2b construit l'ajustement et l'agrégation.
- **Raison (utilisateur) :** ne pas prendre des décisions de confort sur des données arrangées. Repli sur des prix fictifs seulement si aucun fournisseur ne convient.
- **Compromis :** un cycle spec → plan → code de plus.

## D15 — Massive (ex-Polygon) pour les prix, offre gratuite
_2026-12-15 · statut : active_

- **Décision :** `MassiveProvider` pour les cours quotidiens bruts (`adjusted=false`) et les splits.
- **Alternatives écartées :** Tiingo (conservation en base interdite en gratuit), EODHD (1 an d'historique), Twelve Data (pas de splits en gratuit).
- **Vérifié par appels réels :** 500 séances (2024-12-16 à 2026-12-14), split NFLX 10:1 du 2025-11-17.
- **Compromis :** usage personnel seulement, et les conditions demandent de supprimer les données à l'expiration de l'abonnement.

## D16 — Prix bruts stockés, splits à part, ajustement à la lecture
_2026-12-15 · statut : active (ferme la question ouverte de D8)_

- **Décision :** table `corporate_actions(asset_id, ex_date, action_type, ratio, amount)`, limitée au type `split` pour l'instant. SQL ajuste à la lecture, avec les seuls splits déjà exécutés à la date demandée.
- **Raison (utilisateur) :** moins de lignes à réécrire, et on stocke l'histoire, pas seulement la fin du livre.
- **Alternatives écartées :** stocker le prix ajusté, ou les deux.

## D17 — Une interface de source par type de donnée
_2026-12-15 · statut : active_

- **Décision :** `ObservationProvider`, `PriceProvider` et `CorporateActionProvider` séparées (ségrégation des interfaces). Pas d'interface pour les besoins sans cas réel (dividendes, calendrier fiscal, devises).

## D18 — Une correction de cours écrase la valeur, avec un audit par trigger
_2026-12-15 · statut : active (amende D8)_

- **Décision :** `UPDATE` sur `prices`, ancienne valeur archivée par trigger dans `price_revisions`. L'as-of ignore cette archive.
- **Alternatives écartées :** ignorer et signaler ; as-of qui consulte l'archive (reste possible plus tard, rien n'est perdu).
- **Compromis :** après une correction, l'as-of d'un prix présente une valeur qu'on ne connaissait pas encore.

## D19 — Les actifs s'ajoutent par un service, pas par une migration
_2026-12-15 · statut : active_

- **Décision :** commande `add <TICKER>` en 2a ; l'API et l'IHM appelleront le même service plus tard.
- **Raison :** les actions suivies sont des données d'usage, pas une partie de l'application.

## D20 — La liste des splits du fournisseur fait foi
_2026-12-15 · statut : active_

- **Décision :** `refresh` synchronise les splits de l'actif (insertion, mise à jour, suppression), les anciennes lignes étant archivées par trigger. Aucune suppression sur une réponse vide ou incomplète.
- **Alternatives écartées :** synchroniser le futur seulement (doublon si une date passée est corrigée) ; signaler sans effacer (correction manuelle).
- **Raison :** un split déplacé et conservé deux fois fausserait l'ajustement d'un facteur égal au ratio.

## D21 — Une requête SQL par ligne de la matrice, sur une base commune
_2026-12-16 · statut : active (remplace une partie de D4, amende D9)_

- **Décision :** chaque ligne est un fichier dans `meridian/sql/matrix/`, derrière un registre Python. Les splits, la
  dernière valeur connue et le découpage en périodes sont des fonctions SQL écrites une seule fois.
- **Raison (utilisateur) :** même avec 50 indicateurs, 50 petites requêtes restent gérables, sans stratégies à combiner.
- **Alternatives écartées :** fonctions génériques par méthode + catalogue de lignes ; table pré-calculée chaque nuit.
- **Compromis :** des requêtes voisines. La colonne `metrics.aggregation_method` n'est pas lue par le moteur.
- **Portée :** le moteur montre la dernière valeur connue, sans vue as-of. Les vintages restent en base.

## D22 — Inflation calculée sur l'indice non corrigé des variations saisonnières
_2026-12-16 · statut : active_

- **Décision :** la ligne « inflation sur un an » lit `CPIAUCNS` (`US_CPI_NSA`), l'indice du chiffre officiel.
- **Compromis :** une série de plus ; `US_CPI` (corrigé) reste en base.

## D23 — La matrice est servie par lignes
_2026-12-16 · statut : active_

- **Décision :** l'API renvoie `periods` puis `rows[].values`, dans le même ordre. Le résumé d'une plage est calculé côté
  serveur ; l'écran ne calcule rien. Contrat committé dans `docs/api/openapi.json`.
- **Raison (utilisateur) :** les données des indicateurs ne se mélangent pas.
- **Alternatives écartées :** par colonnes (exemple §6.16 de la spec de départ) ; liste de cellules.

## D24 — Écran Angular : grille à la main, Tailwind, thèmes par variables
_2026-12-17 · statut : active_

- **Décision :** la matrice est un vrai `<table>` écrit à la main, stylé par Tailwind v4. Les couleurs ne vivent que
  dans `frontend/src/styles/theme.css` (un bloc par thème, sombre et clair) ; les composants lisent des variables
  sémantiques. Un test impose un contraste d'au moins 4.5 entre chaque couple texte et fond, dans les deux thèmes.
- **Raison :** 8 lignes × 12 colonnes ne justifient pas une bibliothèque de grille ; la sélection par glissé du
  ticket #10 se branche plus simplement sur ses propres cellules.
- **Alternatives écartées :** AG Grid (virtualisation inutile à cette taille, style à contourner) ; couleurs en dur.
- **Compromis :** tri, redimensionnement et virtualisation seront à écrire si le besoin apparaît.

## D25 — Types de l'écran générés depuis le contrat OpenAPI
_2026-12-17 · statut : active_

- **Décision :** `frontend/src/app/api/schema.d.ts` est généré depuis `docs/api/openapi.json` (`npm run types`).
  `npm test` échoue si le fichier committé diffère de la génération.
- **Raison :** le contrat de l'API est la source unique ; un changement côté Python casse la compilation de l'écran.
- **Compromis :** `openapi-typescript` 7 déclare TypeScript 5 en dépendance, Angular 22 embarque TypeScript 6 : une
  entrée `overrides` dans `package.json` force l'accord. À revoir à la prochaine montée de version du générateur.

## D26 — Sélection par glissé sur l'en-tête, résumé demandé au relâchement
_2026-12-18 · statut : active_

- **Décision :** les colonnes de la plage s'allument pendant le glissé, sans appel à l'API ; au relâchement, le
  panneau demande `GET /assets/{ticker}/summary` de `start` de la première colonne à `end` de la dernière. La sélection
  est un état d'écran en indices de colonnes ; elle s'efface quand l'action ou la granularité change.
- **Alternatives écartées :** résumé demandé pendant le glissé (une requête par colonne traversée, annulées) ;
  sélection en dates dans l'URL (routage hors périmètre).
- **Compromis :** pas de réglage des bords après coup ; téléphone (#11) et langues (#12) à part.

## D27 — Libellés sans unité, définitions fournies par l'API
_2026-12-17 · statut : active_

- **Décision :** les libellés de `Row` (`timeline/service.py`) ne contiennent plus d'unité (`Taux Fed`, `Écart au S&P 500`) ;
  l'unité vient du champ `unit`, affichée une seule fois. Chaque ligne porte une `description` descriptive, exposée dans
  `MatrixRow` et `MacroChange`, affichée en `title` dans la grille et le panneau.
- **Raison :** l'écran ajoutait sa propre unité à celle du libellé (`Taux Fed % %`). Libellés et définitions restent
  au même endroit, partagé par la matrice et le résumé.
- **Alternative écartée :** dictionnaire de définitions côté Angular (deux endroits à garder d'accord).
- **Compromis :** le contrat OpenAPI change (champ `description` obligatoire) ; le `title` ne s'affiche qu'au survol.
- **Précision (2026-12-25, D38) :** libellés, définitions et étiquettes fiscales viennent de l'API **dans la langue
  demandée** par `Accept-Language`.

## D28 — Sens des colonnes choisi dans l'écran, l'API reste chronologique
_2026-12-17 · statut : active_

- **Décision :** un bouton de la barre d'outils bascule entre « plus ancien à gauche » (défaut) et « plus récent à
  gauche ». `OrderService` garde le choix dans `localStorage` (`meridian-order`) ; la grille affiche une vue inversée des
  données ; le résumé demande `from` et `to` d'après les dates de la plage, pas d'après la position des colonnes. Changer
  de sens efface la sélection.
- **Raison :** le sens naturel d'une frise est le plus intuitif pour glisser une sélection, mais lire d'abord le plus récent
  est une préférence légitime.
- **Alternatives écartées :** `direction: rtl` en CSS (colonne des métriques à droite, ordre au clavier faux) ;
  paramètre `order` dans l'API (changement de contrat pour un choix purement visuel).
- **Compromis :** les indices de colonnes de l'écran sont ceux de la vue, pas ceux de l'API.

## D29 — Les prix commencent à la première cotation de l'actif
_2026-12-17 · statut : active_

- **Décision :** `assets.listed_on` (nullable) reçoit le `list_date` de Massive à l'ajout, ou au premier `refresh` pour un
  actif existant. La fenêtre de prix commence à `max(aujourd'hui − 731 jours, listed_on)` ; la synchronisation écarte les
  splits antérieurs et supprime les prix et splits déjà en base avant cette date (archivés par les triggers d'audit).
- **Raison :** Massive renvoie l'historique d'un symbole, pas d'une société. SPCX contenait 325 séances d'un autre titre
  (2024-12-16 à 2026-04-06) avant celles de SpaceX (cotée depuis le 2026-06-12).
- **Alternatives écartées :** relire la date à chaque synchronisation (deux fois plus d'appels sous un débit limité) ;
  la deviner depuis les données (fragile).
- **Compromis :** un symbole réattribué reste une limite connue : l'identité d'un actif dépend encore de son ticker.
  Sans `list_date`, rien n'est coupé et un avertissement `no listing date` s'affiche.

## D30 — Fondamentaux : première publication par période, comparatifs écartés
_2026-12-20 · statut : active_

- **Décision :** pour chaque période, on garde le fait au dépôt (`filed`) le plus ancien, tous noms de concept confondus
  ; les comparatifs que EDGAR redonne un an plus tard sont ignorés. Une seule version par observation.
- **Raison (utilisateur) :** le split porte déjà l'information pour recalculer, donc inutile de stocker deux valeurs. Le
  BPA du T1 2025 de NFLX est publié à 6,61 $ en avril 2025 puis redonné à 0,66 $ en 2026 : ce n'est pas une révision.
- **Alternative écartée :** garder toute valeur différente comme nouveau vintage (il faudrait trier les splits des
  vraies corrections).
- **Compromis :** les vraies révisions d'anciens chiffres ne sont pas suivies. Le BPA est ajusté des splits survenus
  **après sa publication** (`published_at < ex_date <= today`), comme les cours.

## D31 — Fondamentaux : trimestre, TTM et variation calculés à la lecture
_2026-12-20 · statut : active_

- **Décision :** EDGAR ne publie pas le T4 seul. On stocke les faits tels que publiés (trimestre, cumuls, année) et le
  SQL dérive le trimestre, le cumul sur 12 mois (`année + cumul en cours − même cumul un an plus tôt`), la variation sur
  un an, la marge et le free cash flow (`fund_quarters`, `fund_ttm`, `fund_yoy`). Le BPA n'a pas de T4 seul : la cellule
  reporte le T3.
- **Raison (utilisateur) :** même logique que le split (D16) : rien de dérivé à resynchroniser.
- **Alternative écartée :** stocker le T4 calculé à l'ingestion.
- **Compromis :** mesuré le 2026-12-20 sur NFLX : 0,9 s en mensuel (9 colonnes), 8,8 s en quotidien (500 colonnes). Pas
  de pré-calcul tant que l'API et l'écran n'ont pas montré un besoin.

## D32 — Identifiant d'entreprise à part, concepts XBRL en constante
_2026-12-20 · statut : active_

- **Décision :** `asset_identifiers(asset_id, scheme, value)` porte le CIK (puis ISIN ou LEI pour l'Europe) ;
  `asset_fiscal_calendar` porte la fin d'exercice. Les noms de concept XBRL sont une constante ordonnée par métrique
  dans `providers/edgar.py` ; le tri se fait dans la fonction pure `normalize`, le service d'ingestion ne change pas.
- **Raison (utilisateur) :** le type d'identifiant dépend de la source, donc pas de colonne dans `assets`.
- **Alternatives écartées :** colonne `cik` sur `assets` ; liste des concepts en base ; exception par société.
- **Compromis :** mesuré sur 32 sociétés, 28 ont les six chiffres (NVAX n'a plus d'investissements depuis 2022) ; XOM,
  PFE et BBW n'ont pas de résultat d'exploitation et JPM, une banque, n'a pas non plus les investissements. Un
  changement de la liste de concepts demande de supprimer les observations d'une société avant de la recharger.

## D33 — Fondamentaux à l'écran : `usd_total`, `marks` parallèle, 7 lignes visibles
_2026-12-21 · statut : active_

- **Décision :** l'API gagne l'unité `usd_total` (montants d'entreprise en dollars ; l'écran affiche des millions) et un
  champ `marks` parallèle à `values` (étiquette fiscale, date de dépôt, `is_new`). L'écran montre 7 lignes de
  fondamentaux et replie les 15 autres derrière « Détails » (état gardé dans `localStorage`). Une valeur nouvelle est en
  gras avec un trait (`--new-mark`), une valeur reportée en gris.
- **Raison (utilisateur) :** 22 lignes repoussent la macro hors de l'écran ; l'unité fait partie du contrat, comme
  `shares` pour le volume ; `values` reste inchangé pour l'existant.
- **Alternatives écartées :** 22 lignes toujours visibles ; l'API qui divise par un million ; `values` en liste d'objets.
- **Compromis :** la date affichée est celle du dépôt auprès de la SEC, pas celle du communiqué (1 à 3 jours plus tôt) :
  la note de l'écran le dit. Une action sans fondamentaux n'a pas de groupe, sans message.

## D34 — Macro mensuelle en vue jour et semaine : dernière valeur publiée
_2026-12-23 · statut : active · révise une règle du moteur d'agrégation_

- **Décision :** en `day` et `week`, Taux Fed, Inflation et Chômage montrent le dernier mois mesuré dont une version est
  publiée au plus tard à la fin de la colonne (ou aujourd'hui), dans sa dernière version connue à cette date, avec une
  marque (mois mesuré, date de publication, nouvelle/reportée). Fonctions SQL `macro_known` et `macro_latest_known`.
- **Raison (utilisateur) :** comprendre une tendance, c'est voir ce que le marché savait le jour où le prix a bougé ; les
  lignes vides en quotidien n'apprenaient rien. Les dates de publication viennent d'ALFRED et sont réelles.
- **Alternatives écartées :** niveau du mois mesuré (affiche un chiffre pas encore publié) ; calcul en Python ;
  pré-calcul par jour.
- **Compromis :** mesuré sur NFLX : 12 colonnes quotidiennes en 0,33 s ; 500 colonnes passent de 5,2 s à 8,4 s (sans
  optimisation, l'écran en demande 12). Les colonnes `month` et plus restent en valeurs connues aujourd'hui : incohérence
  connue, voir les questions ouvertes. L'inflation reste vide quand le mois de base manque (octobre 2025 absent de la
  base : 21 jours vides sur 500 pour NFLX).

## D35 — Déploiement : compose à part, nginx devant l'API, rafraîchissement en tâche
_2026-12-23 · statut : active_

- **Décision :** `deploy/compose.yaml` (distinct du compose de développement) : `db` (PostgreSQL 16, sans port publié),
  `migrate` (dbmate `--wait up`, une fois), `api` (image Python, uvicorn), `web` (Angular compilé, nginx, relaie `/api/`
  vers l'API, publié sur `127.0.0.1:8080`), `jobs` (profil à part, `python -m meridian.refresh` : cours, 4 séries macro
  des lignes, fondamentaux des actions suivies). Mot de passe de la base dans `deploy/.env`, clés dans `.env`.
- **Raison :** l'utilisateur veut un produit lançable d'un bloc ; même chemin `/api` qu'en développement (proxy), donc
  aucun changement de l'écran ; rafraîchissement explicite, déclenché par cron sur l'hôte, sans ordonnanceur à maintenir.
- **Alternatives écartées :** API servant aussi les fichiers de l'écran (mélange) ; ordonnanceur dans un conteneur
  (cron, APScheduler) ; exposition publique (pas d'authentification).
- **Compromis :** vérifié le 2026-12-23 sur base vide : migrations, SPY et NFLX ajoutés, rafraîchissement complet en 20 s,
  matrice de NFLX identique à celle de l'environnement de développement. Pas de HTTPS ni d'authentification : réservé à
  un usage local.

## D36 — Vue annuelle : lignes 12 mois visibles, couverture écrite dans la cellule
_2026-12-23 · statut : active · modifie D33 pour la granularité année_

- **Décision :** en année, les lignes visibles des fondamentaux sont les cumuls sur 12 mois et la marge ; les montants
  trimestriels et les variations sur un an passent dans Détails. En trimestre et en année, la période fiscale couverte
  s'écrit sous la valeur (`T3 2025`, `à fin T3 2025`). Une note dit que l'année affichée n'est pas l'exercice fiscal.
- **Raison :** avis d'un sous-agent spécialiste (autonomie accordée par l'utilisateur) : le cumul sur 12 mois est la
  seule grandeur de taille « année » connue à la fin de la colonne ; un analyste ne survole pas chaque cellule.
- **Alternatives écartées :** exercice fiscal complet dans la colonne (look-ahead) ; statu quo avec infobulle.
- **Compromis :** le cumul sur 12 mois peut encore être pris pour l'exercice ; un seul état Détails pour toutes les
  granularités.


## D37 — Logo : piste A (colonnes de cellules et ligne méridienne)
_2026-12-23 · statut : active · ticket #14_

- **Décision :** le symbole est la piste A : deux colonnes de trois cellules arrondies séparées par une ligne verticale
  violette qui dépasse. Cellules en gris `--muted` (opaques, plus de transparence), ligne en violet de sélection.
  Logotype Geist 500 vectorisé. Fichiers dans `docs/brand/logo/final/`.
- **Raison :** choix de l'utilisateur, après comparaison avec les pistes B, C, N1 à N5, E1 et E2. A est la plus fidèle
  au produit (une matrice coupée à une date). Plusieurs avis indépendants (web designer, psychologie cognitive) la
  jugeaient moins mémorable que d'autres pistes ; l'utilisateur l'assume.
- **Alternatives écartées :** C (M avec une barre, manque de personnalité), E1-3 et e2-2 (arches, plus mémorables mais
  le lien avec la ligne méridienne s'affaiblit), N1 (le décalage se lit comme une baisse).
- **Décisions liées (validées par l'utilisateur) :** pas de couleur de marque, la ligne reste en violet de sélection
  (`--brand` supprimé) ; signature « Tout, au même instant. », « Lire un actif à sa date. » en descriptif ;
  `--warn-ink` déplacé à 55° pour le séparer de `--down-ink` (28°), échelle sans 12 px, lignes de matrice à 32 px
  (28 px en compact), deux graisses, base 14 px.
- **Compromis :** risque d'icône « colonnes » générique ; le logo partage sa couleur avec la sélection, donc jamais sur
  la heatmap ni accolé à un élément sélectionné. Le front n'est pas modifié : les nouveaux tokens et `--warn-ink` sont
  à brancher dans un ticket à part.

## D38 — Français et anglais : dictionnaire à l'exécution, textes de données par l'API, messages codés
_2026-12-25 · statut : active · ticket #12_

- **Décision :** l'écran traduit ses propres textes avec un dictionnaire maison (`i18n.ts`, ~55 clés, test de parité
  fr/en) et un `I18nService` à signal ; la bascule se fait sans rechargement et se garde dans `localStorage`
  (`meridian-lang`), français par défaut. L'API donne libellés, définitions et `T3 2025` / `Q3 2025` selon
  `Accept-Language` (`Content-Language`, `Vary`). Avertissements et erreurs portent `code` et `params` (énumérations
  du contrat) ; la phrase anglaise reste pour la ligne de commande. Nombres : virgule décimale et espace fine en
  français, point et virgule en anglais.
- **Raison :** avis d'un sous-agent architecte i18n : un build par langue (`@angular/localize`) est trop lourd pour un
  sélecteur et un seul utilisateur ; les définitions décrivent un calcul du backend (D27) ; un code de message ne
  casse pas quand la phrase change, et un code sans traduction se voit (repli sur la phrase anglaise).
- **Écarts à la spec (pris en autonomie) :** pas de détection de la langue du navigateur (le français reste le
  défaut) ; les dates restent en ISO et les colonnes gardent `2026-Q2` / `2026-W11` et les lettres D/W/M/Q/Y,
  notations neutres ; l'en-tête est posé par les services, pas par un intercepteur.
- **Compromis :** les textes des lignes vivent en deux langues dans `timeline/service.py` ; une nouvelle ligne doit
  avoir son anglais (test `test_every_row_has_an_english_text`). Le texte de la ligne de commande reste en anglais.


## D39 — CI sur GitHub Actions, livraison par images sur ghcr.io
_2026-12-25 · statut : active · ticket #24_

- **Décision :** un workflow `ci.yml`, trois jobs : `backend` (ruff, pytest avec testcontainers), `frontend`
  (contrat des types, Vitest, build), `images` (sur `main` au vert seulement : API, écran et migrations poussées sur
  ghcr.io, tag du commit et `latest`). Le compose de déploiement tire ces images via `compose.images.yaml`.
- **Raison :** le dépôt est sur GitHub, Actions et ghcr.io viennent sans service de plus ; les runners Ubuntu ont
  Docker, donc les tests SQL tournent comme en local sur un vrai PostgreSQL (D11). Il n'y a pas encore de serveur :
  la livraison s'arrête au registre, le déploiement reste un `pull` sur la machine cible.
- **Alternatives écartées :** déploiement SSH automatique vers un VPS (pas de serveur aujourd'hui) ; construire les
  images à chaque pull request (lent, rien à publier) ; migrations montées depuis le dépôt en production (la machine
  cible n'aurait pas besoin du code).
- **Compromis :** les paquets ghcr.io sont privés par défaut (connexion nécessaire pour tirer) ; `latest` bouge à chaque
  push sur `main`, figer `MERIDIAN_TAG` pour une version stable.

## D40 — Vue à une date passée : la date de connaissance remplace « aujourd'hui »
_2026-12-25 · statut : active · ticket #23_

- **Décision :** `as_of` sur `/matrix` et `/summary` ; l'API calcule tout comme si l'on était ce jour-là
  (`today = min(as_of, aujourd'hui)`, dernière colonne celle qui contient la date). `latest_values()` est remplacée
  par `known_values(jour)` : dernière version publiée au plus tard ce jour-là. Écran : champ « Connu au », bouton
  « Aujourd'hui », bandeau tant qu'une date est choisie.
- **Raison :** toutes les fonctions SQL prenaient déjà `p_today` (splits connus, dépôts, macro quotidienne) ; seule
  `latest_values()` laissait passer des révisions postérieures. Un seul paramètre suffit.
- **Effet de bord voulu :** la vue normale ne montre plus une valeur dont la date de publication est dans le futur
  (cas d'une donnée de test ou d'une source mal datée) ; l'assistant de test `add_values` publie maintenant le
  lendemain de la période.
- **Compromis :** les prix n'ont pas de date de publication : une séance est connue le jour même. Les splits sont
  pris à leur date d'effet, pas à leur date d'annonce.

## D41 — Suivre une action depuis l'écran : prix dans la requête, dépôts SEC en tâche de fond
_2026-12-25 · statut : active · ticket #22 · avis d'un sous-agent architecte backend_

- **Décision :** `POST /assets {ticker}` charge les cours dans la requête (quelques secondes ; un ticker inconnu
  répond tout de suite), puis lance les dépôts SEC en tâche de fond sur leur propre connexion ; leur état vit dans
  `asset_sync` (`pending`, `done`, `failed`, `none` pour un fonds) et l'écran le relève toutes les 3 s.
  `DELETE /assets/{ticker}` met `assets.tracked` à faux et garde les données ; SPY est protégé.
- **Garde-fous :** ticker validé (`^[A-Z][A-Z0-9.-]{0,9}$`) ; écriture refusée si `Origin` n'est pas une adresse
  locale (formulaire d'un autre site, rebinding DNS), liste étendue par `MERIDIAN_ALLOWED_HOSTS` ; un seul ajout à
  la fois (verrou consultatif PostgreSQL) ; l'ajout est validé avant la tâche de fond (`conn.transaction()`).
- **Alternatives écartées :** tout en synchrone (jusqu'à une minute d'attente) ; file en base relevée par le
  scheduler (une boucle de plus pour un utilisateur) ; suppression des données au retrait (perd l'historique
  bitemporel, sept suppressions ordonnées).
- **Compromis :** une tâche perdue au redémarrage de l'API laisse `pending` jusqu'au rafraîchissement de la nuit, qui
  recharge les dépôts de toutes les actions suivies ; l'API détient maintenant les clés des sources ; un seul worker
  uvicorn tant que les tâches tournent dans le processus. Pas de plafond d'actions suivies (un utilisateur).

## D42 — La vue jour calcule une fois par publication, pas une fois par colonne
_2026-12-26 · statut : active · ticket #25 · choisie avec l'utilisateur_

- **Mesure :** vue jour NFLX sur 500 colonnes, 8,07 s dont 8,00 s de SQL et 0,07 s d'assemblage Python. Les lignes
  de fondamentaux et la macro mensuelle rappelaient leur fonction pour chaque colonne alors que la valeur ne change
  qu'à une publication (8 publications du chiffre d'affaires en deux ans).
- **Décision :** chaque requête lit une fois les dates de publication (`fund_publications`, `macro_publications`),
  donne à chaque colonne la dernière date connue à sa fin, calcule une fois par date distincte et rejoint. Calcul à
  la volée conservé, `as_of` inchangé.
- **Alternatives écartées :** table matérialisée (donnée dérivée qui peut diverger de sa source, bitemporel à
  stocker) ; cache de la réponse (ne corrige ni le premier appel ni une nouvelle date `as_of`, règle « mesure
  avant cache »).
- **Résultat :** de bout en bout 8,4 s → 0,96 s (vue jour), 0,35 s → 0,21 s (vue mois). Contrôle : 700
  comparaisons ancien/nouveau SQL sur les données réelles, aucune différence ; test de cohérence colonne par colonne.
- **Reste :** US10Y (0,34 s, série quotidienne) et `known_values` calculé sur toute la base (inflation 0,16 s).
  Mesure : `backend/scripts/profile_matrix.py NFLX day 500`.

## D43 — Page de présentation : dossier `site/` statique, captures sans cours
_2026-12-26 · statut : active · ticket #26_

- **Décision :** page de présentation en HTML et CSS dans `site/` (français à la racine, anglais dans `en/`), sans
  script, sans police ni requête externe, publiable ensuite par GitHub Pages. Bouton principal vers le dépôt ; pas de
  bouton « Ouvrir l'application » tant qu'il n'existe pas de démo publique. Trois captures de l'application réelle
  (grille, période sélectionnée, « connu au »), en sombre et en clair, FR et EN, produites par `site/tools/capture.mjs`.
- **Raison :** l'application est réservée à un usage local (D35) ; la page doit donc vivre à part. Public visé : futurs
  utilisateurs. Structure et textes écrits avec un sous-agent web designer et rédacteur, qui a déconseillé la vidéo.
- **Alternatives écartées :** route dans l'application Angular (aussi locale qu'elle) ; artifact (privé, hors du dépôt) ;
  bascule de langue en JavaScript ; vidéo ou GIF du glissé ; inscription par e-mail (stockage et vie privée).
- **Compromis :** les lignes issues des cours sont masquées sur les captures, faute d'avoir vérifié les conditions de
  redistribution de Massive alors que le dépôt est public. Tokens et logo sont des copies, comparées à leur source par
  `site/tests/site.test.mjs`. `--faint` du front diffère de `brand-tokens.css` : il n'est pas utilisé sur le site.
  La page n'est pas publiée : l'activation de GitHub Pages reste à l'utilisateur.

### D44 — Accueil en trois scènes (variante B du banc)

Après comparaison des accueils A, B et C (banc jetable, retiré ensuite ; il reste dans l'historique git, commit `956f66e`), la page garde **B · Scènes** : trois gestes (lire, choisir, remonter),
texte collant à gauche et une capture réelle par scène. Raison : chaque scène montre une capture de l'application et un geste du produit.
L'apparition au défilement est en CSS seul (`animation-timeline: view()`, opacité plancher 0,3, désactivée avec `prefers-reduced-motion`),
donc la page reste sans script. Le banc contenait un script, d'où sa place hors de `site/`.
