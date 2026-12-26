# État du projet

_Dernière mise à jour : 2026-12-25_

## Phase actuelle

**Sous-projets 1 à 3 livrés sur `main`. Sous-projet 4 (front matrice) : livraisons 1 (la grille, #8) et 2 (sélection et détail de la période, #10) faites. Restent le téléphone (#11) et le français/anglais (#12). Fondamentaux US (#13) : livraison 1 faite (ingestion EDGAR, 22 lignes SQL, commande `meridian.matrix`) ; livraison 2 (API et écran) faite.**

Fondamentaux, preuve sur NFLX réel (2026-12-20) : 714 faits chargés, rejeu = 0 inséré ; T3 2025 de 11 510,31 M$ nouveau en octobre 2025, T4 de 12 050,76 M$ nouveau en janvier 2026, pas de T4 en décembre, BPA T1 2025 à 0,66 $ après le split. Temps : 0,9 s en mensuel (9 colonnes), 8,8 s en quotidien (500 colonnes), à surveiller pour l'API. Le premier appel après l'ingestion a dépassé 120 s, sans doute faute de statistiques de table (non prouvé).

Preuve sur données réelles faite le 2026-12-10 : 4188 vintages du PIB chargés depuis FRED, un second passage n'ajoute rien, et le T1 2020 vaut 18987.877 au 2020-05-01 contre 19010.848 au 2020-12-31.

## Fait

- [x] Spec de départ lue (`docs/reference/financial-timeline-research.md`)
- [x] Maquette retenue : direction A « Financial OS » (`docs/reference/design-canvas.md`)
- [x] Nom choisi : **Meridian**
- [x] Identité de marque (#14) : logo piste A, charte visuelle, voix, signature ; fichiers dans `docs/brand/`, décision D37. Reste à brancher dans le front (tokens, favicon) : ticket à ouvrir
- [x] Page de présentation (#26) : `site/`, FR et EN, trois captures de l'application sans les cours, test `node --test site/tests/site.test.mjs` ; non publiée (D43)
- [x] Cadrage : plan C (pour soi d'abord, frontières propres ensuite)
- [x] Critère de stack : choisie sur le besoin, pas sur la familiarité
- [x] Sources de données : gratuit d'abord, derrière des interfaces par type (`ObservationProvider`, `PriceProvider`, `CorporateActionProvider` et `AssetDirectory`)
- [x] Approche d'agrégation : à la volée en SQL, matérialisation seulement après mesure
- [x] Découpage en 4 sous-projets validé (`docs/ROADMAP.md`)
- [x] Fichiers de passation créés (`CLAUDE.md`, `AGENTS.md`, `docs/*`)

## Reste à faire pour le sous-projet 1 (socle de données)

- [x] Présenter et valider les sections de design restantes : schéma de données, interface `Provider`, contraintes bitemporelles, stratégie de test, environnement de développement
- [x] Écrire la spec dans `docs/superpowers/specs/YYYY-MM-DD-data-foundation-design.md`, la relire avec l'utilisateur et l'approuver
- [x] `git init` et premier commit de la spec
- [x] Écrire le plan d'implémentation (skill writing-plans), le faire approuver et choisir la méthode d'exécution

## Prochaine action

Fondamentaux, livraison 2 faite (API : `usd_total` et `marks` ; écran : groupe « FONDAMENTAUX », bouton Détails, jeton
`--new-mark`). Preuve du 2026-12-21 sur NFLX réel : les 360 cellules de `/assets/NFLX/matrix` (mensuel, 30 lignes) égalent
la sortie de `python -m meridian.matrix NFLX` (0 écart, arrondi au centième) ; réponse en 0,29 s. Mesurée directement sur
l'API (:8000), pas via le proxy `ng serve`. Le rendu n'a pas été regardé dans un navigateur par l'assistant (extension
Chrome non connectée) : **à vérifier à l'œil** (gras et trait, gris, infobulle, bouton Détails). Macro en quotidien (#15) faite le 2026-12-23 (D34). Lisibilité de l'écran (#16) faite le 2026-12-23 (légende, absent en `--faint`, dates collantes, détails en retrait,
lecteur d'écran, définitions en langage courant). Déploiement Docker (#17) fait le 2026-12-23 (`deploy/compose.yaml`, D35). Vue annuelle sur 12 mois (#18) faite le 2026-12-23 (D36). Téléphone et clavier (#11) faits : deux touchers ou Entrée
sur deux en-têtes choisissent une plage, panneau en feuille du bas sous 1024 px. Suivi d'une action depuis l'écran (#22, D41), vue à une date passée (#23, D40), détail de période avec fondamentaux (#20), CI/CD (#24, D39) et rafraîchissement planifié (#21, service
`scheduler`, 23:30 UTC les jours ouvrés) et charte dans l'écran (#19 : logo aux couleurs du thème, favicon et icône,
nouveaux jetons, `--warn-ink` changé, plus de 12 px, lignes à 32/28 px, marqueur `~` sur les avertissements) faits
le 2026-12-25. `--faint` garde les valeurs de l'écran : celle de la charte en sombre tombe sous 3:1. Rendu regardé
dans Chromium (Playwright) dans les deux thèmes.
Langues (#12)
faites le 2026-12-25 (D38) : bouton « English / Français » dans la barre ; remarques de relecture (#7) closes. Le panneau « Period detail » n'affiche rien sur les fondamentaux : à décider
après avoir vu la grille.

Limite connue (choix de l'utilisateur, option 1) : à dépôt égal, `RevenueFromContract…` passe avant `Revenues` ; une société qui publie les deux avec des périmètres différents pourrait avoir un trimestre dérivé faux. Non vérifié sur une société réelle.

À noter pour la suite : `EdgarClient` n'a pas de nouvel essai (3 `ReadError` sur ~35 appels pendant la mesure) ; actions européennes via ESEF en sous-projet à part.

## Décisions de schéma prises (2026-10-13)

- D7 : table `observations` unique pour fondamentaux et macro, avec `observation_vintages` (valeur + `published_at`, append-only).
- D8 : prix bruts dans `prices` à part, exposés avec le reste via la vue `v_observations`.
- D9 : métriques dérivées = fonctions SQL derrière un registre (calculateur Python possible plus tard).
- D10 : ingestion idempotente, `published_at_source`, as-of strict/souple, table `ingestion_runs`, pas de file de retry.
- D11 : tests SQL sur un vrai PostgreSQL jetable (un conteneur par session, transaction annulée par test).
- D12 : modèle de domaine + repositories, psycopg 3 et fichiers SQL, pas d'ORM.
- D13 : migrations avec dbmate.
- Spec écrite, approuvée, committée et poussée : `docs/superpowers/specs/2026-10-16-data-foundation-design.md`.
- Plan d'implémentation écrit : `docs/superpowers/plans/2026-10-16-data-foundation.md` (9 tâches). Exécuté et relu.
- Diagramme à jour : `docs/diagrams/data-model.md`.

## Code produit

Backend Python + PostgreSQL dans `backend/` : schéma, vue `v_observations`, repositories, requêtes as-of, service d'ingestion, `FredProvider` et commande `python -m meridian.ingest`.

Prix réels (2a) : tables `corporate_actions` et d'audit, `MassiveProvider`, service des prix et commandes `python -m meridian.market add|refresh`. Preuve du 2026-12-15 sur données réelles : 500 séances NFLX, 3 splits, second passage sans effet. Elle a révélé des séances datées un jour trop tôt (horodatages Massive à 02:00 UTC), corrigé : la date de séance est la date UTC.

Écran (livraison 1) : dossier `frontend/` (Angular 22, Tailwind v4, thèmes sombre et clair), types générés depuis l'OpenAPI, lancement décrit dans le `README.md`. Le rendu a été comparé aux chiffres de `meridian.matrix` dans les 5 granularités (aucun écart) ; il n'a pas été regardé dans un vrai navigateur par l'assistant (extension Chrome non connectée) : à vérifier à l'œil.

Panneau « Period detail » (livraison 2) : glissé sur l'en-tête, résumé de l'API au relâchement. Les entrées du panneau ont été comparées à `curl …/summary` via le proxy dans 5 cas (plage normale, mois en cours, une colonne, début d'historique, plage inversée) : réponses identiques ; le rendu n'a pas été regardé dans un navigateur par l'assistant (extension Chrome non connectée).

## Remarques de relecture des langues (#12), laissées pour plus tard

- `Notice` (sous-classe de `str`) casse `copy`, `pickle` et `model_copy(deep=True)` ; rien ne s'en sert aujourd'hui.
- `Accept-Language` : l'ordre compte, pas les `q` (`fr;q=0, en` donne `fr`) ; l'écran n'envoie qu'une langue.
- Les réponses d'erreur n'ont pas `Content-Language` ni `Vary` (leur corps ne dépend pas de la langue).
- Un 422 sur plusieurs paramètres ne nomme que le premier.
- Bascule de langue et changement d'action dans le même cycle : une requête de résumé inutile, aussitôt annulée.

## Remarques de relecture (#7)

Corrigées le 2026-12-23 : date de cotation future ignorée (elle aurait effacé l'historique), `list_date` non textuel
en `MassiveError`, avertissement « no splits returned » seulement si la source n'en renvoie aucun, période `daily` de
FRED, grille tolérante à une réponse sans `marks`, lignes de plus de 120 colonnes, mocks restaurés après chaque test.

Acceptées en l'état (limites connues) :
- `AsOfValue` n'expose pas la source (une seule source par métrique aujourd'hui).
- `Provider.publishes_exact_dates` n'est lu nulle part (prévu pour des sources sans date exacte).
- `FredProvider` date `published_at` à 00:00 UTC : sans effet sur les colonnes quotidiennes, qui s'arrêtent en fin de
  journée (D34) ; seul un usage intrajournalier serait faussé.
- `ingest.py` ne committe qu'en fin de run : la ligne `running` n'est pas visible pendant le run.
- Une action sans `list_date` chez Massive est relue à chaque `refresh` (un appel de plus).

## Livré le 2026-12-17

Libellés sans doublon d'unité avec définitions au survol (D27), bouton de sens des colonnes (D28), prix bornés à la première cotation (D29). Sur la vraie base : SPCX ramené à 129 séances (2026-06-12 → 2026-12-15), 325 lignes archivées dans `price_revisions`. Les autres actions n'ont pas encore de `listed_on` : il est rempli à leur prochain `refresh`.

## Questions ouvertes

- Colonnes `month` et plus en valeurs connues aujourd'hui (révisées), alors que `day`/`week` sont as-of (D34) : vue
  as-of complète à décider
- Périodes fiscales : avec les fondamentaux (D21)

- Changements d'année de base du PIB réel : les vintages d'un même trimestre ne sont pas toujours comparables entre eux (entrée du sous-projet 2)
- Performance d'ingestion sur de gros volumes (à mesurer)
- Dates antérieures à ALFRED : comment représenter les vintages avant la couverture d'ALFRED
- Conditions d'usage exactes des sources de prix gratuites : à vérifier avant de s'y fier

## Relecture finale (2026-12-25) : points mineurs laissés ouverts

- `same_site` ne compare que le nom d'hôte : une autre page servie sur un autre port de `localhost` peut écrire.
- `schedule.py` : le commentaire sur l'heure de clôture US est faux (21:00 UTC en hiver, 20:00 en été) ; une heure
  après minuit UTC sauterait la séance du vendredi ; `scheduler` et `jobs` peuvent lancer `refresh` en même temps.
- `compose.yaml` : `${MERIDIAN_REFRESH_AT:-23:30}` est lu dans l'environnement de compose, avant `../.env`.
- CI : images construites pour amd64 seulement ; `!reset` demande Compose ≥ 2.24.
- Barre : le `max` du champ date est figé au chargement ; le bandeau affiche la date au format ISO brut.

## Performance de la vue jour (#25, D42) — 2026-12-26

Vue jour NFLX sur 500 colonnes : 8,4 s → 0,96 s de bout en bout ; vue mois 0,35 s → 0,21 s. Chaque ligne de
fondamentaux et de macro mensuelle calcule une fois par publication. Prochaine piste, à décider ensemble après
mesure : US10Y (0,34 s) et `known_values` sur toute la base. Outil : `backend/scripts/profile_matrix.py`.
