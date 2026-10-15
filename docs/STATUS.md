# État du projet

_Dernière mise à jour : 2026-10-16_

## Phase actuelle

**Sous-projet 1 (socle de données) implémenté, 9 tâches relues. Sous-projet 2 (moteur d'agrégation) à brainstormer.**

La preuve sur données réelles (étape 5 de la tâche 9) reste à lancer par l'utilisateur : clé API FRED dans `.env`, exporter les variables (`set -a; source .env; set +a`, la commande Python ne lit pas `.env`, dbmate si), puis `python -m meridian.ingest US_GDP`.

## Fait

- [x] Spec de départ lue (`docs/reference/financial-timeline-research.md`)
- [x] Maquette retenue : direction A « Financial OS » (`docs/reference/design-canvas.md`)
- [x] Nom choisi : **Meridian**
- [x] Cadrage : plan C (pour soi d'abord, frontières propres ensuite)
- [x] Critère de stack : choisie sur le besoin, pas sur la familiarité
- [x] Sources de données : gratuit d'abord, derrière une interface `Provider`
- [x] Approche d'agrégation : à la volée en SQL, matérialisation seulement après mesure
- [x] Découpage en 4 sous-projets validé (`docs/ROADMAP.md`)
- [x] Fichiers de passation créés (`CLAUDE.md`, `AGENTS.md`, `docs/*`)

## Reste à faire pour le sous-projet 1 (socle de données)

- [x] Présenter et valider les sections de design restantes : schéma de données, interface `Provider`, contraintes bitemporelles, stratégie de test, environnement de développement
- [x] Écrire la spec dans `docs/superpowers/specs/YYYY-MM-DD-data-foundation-design.md`, la relire avec l'utilisateur et l'approuver
- [x] `git init` et premier commit de la spec
- [x] Écrire le plan d'implémentation (skill writing-plans), le faire approuver et choisir la méthode d'exécution

## Prochaine action

Lancer la preuve sur données réelles (clé FRED requise), puis brainstormer le sous-projet 2 (moteur d'agrégation). Une question ou une décision à la fois.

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

## Questions ouvertes

- Prix brut ou ajusté pour les rendements (entrée du sous-projet 2)
- Performance d'ingestion sur de gros volumes (à mesurer)
- Dates antérieures à ALFRED : comment représenter les vintages avant la couverture d'ALFRED
- Conditions d'usage exactes des sources de prix gratuites : à vérifier avant de s'y fier
