# Feuille de route

Chaque sous-projet suit son propre cycle : **spec écrite → plan → implémentation (tests d'abord)**. Ne commence pas le suivant avant que le précédent soit livré et vérifié.

| # | Sous-projet | Contenu | Livrable vérifiable | Statut |
|---|---|---|---|---|
| 1 | **Socle de données** | Schéma PostgreSQL (actifs, métriques, observations bitemporelles, sources, vintages), interface `ObservationProvider`, premier fournisseur FRED pour le macro | On charge des séries macro réelles et on prouve une requête « as-of » (ce qu'on savait à une date passée, y compris après révision) | Livré |
| 2a | **Prix réels** | `MassiveProvider`, cours bruts et splits (`corporate_actions`), interfaces de source par type | NFLX cote 1112.17 au 2025-11-14 en base, avec son split du 2025-11-17 | Livré |
| 2b | **Moteur d'agrégation** | Base commune SQL (splits, dernière valeur, périodes calendaires), une requête par ligne, commande `meridian.matrix`. Périodes fiscales reportées | NFLX nov. 2025 : 107.58, -3.85 %, -4.04 points face au S&P 500 | Livré |
| 3 | **API de timeline** | FastAPI en lecture : actions suivies, matrice par lignes, résumé d'une plage | NFLX réel via `curl`, contrat OpenAPI testé | Livré |
| 4 | **Front matrice** | Grille « Financial OS », sélection par glissé sur l'en-tête, panneau Period detail, granularité D/W/M/Q/Y, thèmes sombre et clair | L'écran de la maquette fonctionne sur de vraies données de l'API | Livraisons 1 (grille) et 2 (sélection, détail) faites ; téléphone au ticket #11, français/anglais au ticket #12 |

## Extensions (après le sous-projet 4, chacune avec son cycle)

- Fondamentaux via SEC EDGAR (revenue, EPS, marges, FCF…), avec leurs vraies dates de dépôt : lot 1 (ticket #13), livraison 1 faite (ingestion et lignes SQL), livraison 2 (API et écran) à faire ; actions européennes en sous-projet à part
- Prix quotidiens et rendements
- Événements (earnings, FOMC, CPI…) et vue Event timeline
- Vue Context (Company × Macro) et groupes de contexte
- Comparaison multi-actifs
- Métriques personnalisées et vues sauvegardées
- Ajouter un actif depuis l'IHM (API puis bouton, sur le service du 2a, D19)
- Estimations EPS et « surprise » (fournisseur payant derrière une interface de source)
- Ouverture à d'autres utilisateurs (authentification, licences de données)

## MVP

Environ 30 à 40 métriques maximum (liste en §6.20 de la spec). Ne pas viser les ~700 KPI de Stock Rover.
