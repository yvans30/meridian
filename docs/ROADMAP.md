# Feuille de route

Chaque sous-projet suit son propre cycle : **spec écrite → plan → implémentation (tests d'abord)**. Ne commence pas le suivant avant que le précédent soit livré et vérifié.

| # | Sous-projet | Contenu | Livrable vérifiable | Statut |
|---|---|---|---|---|
| 1 | **Socle de données** | Schéma PostgreSQL (actifs, métriques, observations bitemporelles, sources, vintages), interface `Provider`, premier fournisseur FRED pour le macro | On charge des séries macro réelles et on prouve une requête « as-of » (ce qu'on savait à une date passée, y compris après révision) | Implémenté, preuve sur données réelles à faire |
| 2 | **Moteur d'agrégation** | Dimension temps (calendaire et fiscale), fonctions SQL par méthode d'agrégation (`COMPOUND`, `END_OF_PERIOD`, `SUM`, `AVERAGE`, `LAST`) | Tests unitaires sur des valeurs connues (compounding, CPI, trimestres fiscaux) | À faire |
| 3 | **API de timeline** | Endpoint (FastAPI) qui renvoie la réponse JSON de la spec (§6.16) pour un actif, une période et une granularité | Réponse correcte pour un cas de référence, plus un test de contrat | À faire |
| 4 | **Front matrice** | Grille « Financial OS », sélection par glissé sur l'en-tête, panneau Period detail, granularité D/W/M/Q/Y, thème sombre | L'écran de la maquette fonctionne sur de vraies données de l'API | À faire |

## Extensions (après le sous-projet 4, chacune avec son cycle)

- Fondamentaux via SEC EDGAR (revenue, EPS, marges, FCF…), avec leurs vraies dates de dépôt
- Prix quotidiens et rendements
- Événements (earnings, FOMC, CPI…) et vue Event timeline
- Vue Context (Company × Macro) et groupes de contexte
- Comparaison multi-actifs
- Métriques personnalisées et vues sauvegardées
- Estimations EPS et « surprise » (fournisseur payant derrière `Provider`)
- Ouverture à d'autres utilisateurs (authentification, licences de données)

## MVP

Environ 30 à 40 métriques maximum (liste en §6.20 de la spec). Ne pas viser les ~700 KPI de Stock Rover.
