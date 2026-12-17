# Écran matrice, livraison 1 : la grille (ticket #8)

_2026-12-17 · statut : à approuver_

## Intention

Afficher à l'écran la matrice d'une action, comme la maquette (direction A « Financial OS »), en thème sombre ou clair, avec les
données de l'API du sous-projet 3. L'écran ne calcule rien : il met en forme.

## Objectifs

- Choisir une action parmi celles de `GET /assets`, et une granularité parmi D, W, M, Q, Y (touches 1 à 5).
- Afficher 12 colonnes et les 8 lignes de l'API, groupées comme la maquette.
- Couleurs de la maquette : bleu pour la hausse, orange pour la baisse, intensité selon l'ampleur.
- Montrer les périodes partielles, les avertissements, le chargement et les erreurs.
- Deux thèmes, sombre et clair, avec un bouton pour basculer.

## Hors périmètre

Sélection et panneau de détail (ticket #10), défilement dans le temps, recherche ⌘K, menu latéral, événements,
fondamentaux, P/E, VIX, phrases au survol, mobile, traductions, routage, authentification.

## Écran

```
Meridian                                                    RESEARCH · NO ORDER ENTRY
[ NFLX v ]  Netflix Inc · STOCK       [D] [W] [M] [Q] [Y]      TOUCHES 1-5   [ sombre | clair ]
! avertissement de l'API (bandeau jaune, une ligne par message)
INDICATEUR                  2026-01   2026-02  ...  2026-12*
v PERFORMANCE
  Clôture ajustée   usd      96.15     ...
  Rendement %       percent  +2.55  (fond bleu ou orange selon l'ampleur)
  Écart au S&P 500  points   -4.1
v MARCHÉ
  Volume ajusté     shares   ... en millions
v MACRO · US
  Taux Fed, Taux 10 ans, Inflation sur un an, Chômage
```

- **Groupes** : l'écran associe la clé de ligne (`close`, `return`, `spread` → PERFORMANCE ; `volume` → MARCHÉ ;
  `fed_funds`, `us10y`, `inflation`, `unemployment` → MACRO · US). Une clé inconnue va dans AUTRES, sans erreur.
- **En-têtes** : `2026-03` (mois), `2026-03-12` (jour), `2026-W11` (semaine), `2026-Q1`, `2026` ; calculés depuis
  `periods[].start` sans appeler de calendrier. Une période partielle porte `*` et un sous-titre « partielle ».
- **Formats** : point décimal. `usd` et `percent` à 2 décimales, `points` à 1, `shares` en millions à 1 décimale.
  Valeur absente : `—`. Les lignes `return` et `spread` portent le signe `+` ou le vrai moins `−` ; les autres,
  seulement le moins (un taux de 4.02 n'est pas « +4.02 »).
- **Intensité** de la ligne `return` (seuils de la maquette, en % par granularité) : faible sous le premier seuil,
  moyenne jusqu'au second, forte au-delà. D : 1.5 et 4 ; W : 3 et 8 ; M : 5 et 15 ; Q : 10 et 30 ; Y : 20 et 80.
  La ligne `spread` colore seulement le texte.
- **États** : chargement (la grille précédente reste grisée), erreur de l'API (le `detail` est affiché à la place de la
  grille), aucune action suivie (message qui donne la commande `market add`).
- **Choix initial** : la première action de `GET /assets` ; granularité M. Rien n'est mémorisé après rechargement,
  sauf le thème.
- **Thème** : au premier lancement, celui du système (`prefers-color-scheme`) ; le bouton bascule et le choix est
  gardé dans le navigateur. Le thème est un attribut `data-theme` sur la page.

## Architecture

```mermaid
flowchart LR
  API[API Python, 127.0.0.1:8000] -->|proxy /api| S[MatrixService, signals]
  S --> A[AppComponent]
  A --> T[Barre : action et granularité]
  A --> G[MatrixGrid : tableau]
  A --> W[Bandeau d'avertissements]
  C[docs/api/openapi.json] -.->|types générés| S
```

- Dossier `frontend/` à la racine. Composants autonomes, signals, dernière version d'Angular (22 à ce jour).
- Le serveur de développement relaie `/api/*` vers l'API en retirant `/api` : pas de CORS (spec de l'API).
- **Types** : générés depuis `docs/api/openapi.json` (commande `npm run types`), fichier généré committé. Un test échoue
  si la régénération change le fichier : le contrat Python et l'écran ne peuvent plus diverger en silence.
- Le tableau est un vrai `<table>` (accessibilité), stylé en CSS Grid-like par Tailwind.

## Précisions

- **Débuts de période** : toujours canoniques (lundi ISO, 1er du mois, du trimestre ou de l'année), même pour une période
  partielle : `matrix_periods` les calcule avec `date_trunc`. Le numéro de semaine et l'année de `2026-W11` sont ceux
  de la norme ISO (le 29 décembre 2025 est en `2026-W01`).
- **Intensité de `return`** : sur la valeur absolue, comme la maquette. Au-dessus du second seuil (inclus) : forte ;
  au-dessus du premier (inclus) : moyenne ; sinon faible. Teintes bleu `rgba(90,176,255,…)` ou orange
  `rgba(255,159,67,…)` avec 0.08, 0.24 et 0.48 d'opacité, texte blanc sur la forte. Valeur absente : aucune teinte.
  Le fichier `A-FinancialOS.dc.html` de la maquette fait foi pour ces valeurs.
- **`spread`** : texte bleu clair `#9FCFFF` si positif, orange clair `#FFC08A` si négatif, sans variation d'intensité.
  Les autres lignes restent neutres.
- **Unités** affichées dans la colonne de gauche : `usd` → `$`, `percent` → `%`, `points` → `pts`, `shares` → `M`.
  Un petit volume s'affiche `0.0`.
- **Erreurs** : toute réponse d'erreur (404, 422, 503, 500) passe par le même état, qui affiche `detail`. « Aucune
  action suivie » correspond à `GET /assets` qui renvoie `[]`.
- **Appels concurrents** : une réponse plus ancienne que la dernière demande est ignorée.
- **Touches 1 à 5** : ignorées quand le focus est dans une liste ou un champ, et avec un modificateur (Ctrl, ⌘, Alt).
- **Données de test** : NFLX est dans la base de développement. La réponse de référence est enregistrée une fois avec
  `curl` sur l'API lancée (`python -m meridian.api`) puis committée.
- **Lancer l'ensemble** : l'API avec `python -m meridian.api`, l'écran avec `npm start` dans `frontend/` ; le README
  donne les deux commandes.
- **Tests** : lanceur par défaut d'Angular. `npm test` vérifie d'abord les types générés (`npm run types:check`, qui
  régénère et compare), puis lance les tests de l'écran.

## Thème clair

Tous les composants ne lisent que des variables sémantiques (`--surface`, `--panel`, `--line`, `--ink`, `--muted`,
`--up`, `--down`, `--warn`, teintes d'intensité), définies une fois par thème dans un seul fichier CSS. Palette claire
proposée (à ajuster à l'œil) : fond `#F6F7F9`, panneaux `#FFFFFF`, filets `#E1E4E9`, texte `#14181E`, secondaire
`#5B6472`, hausse `#1F6FD1`, baisse `#C8620A`. Bleu pour la hausse et orange pour la baisse restent la convention, dans
les deux thèmes (lisible par les daltoniens). En clair, l'intensité forte est une teinte pleine à texte blanc.

**Contraste** : un test lit ce fichier CSS et exige un rapport d'au moins 4.5 entre chaque couple texte et fond, dans les
deux thèmes (y compris les teintes d'intensité mélangées au fond de la grille).

## Approches envisagées : la grille

| Approche | Pour | Contre |
|---|---|---|
| **1. À la main** (retenue) | fidèle à la maquette, aucune dépendance, sélection à écrire (livraison 2) | un peu de code |
| 2. AG Grid | tri, filtres, virtualisation | style à contourner, sélection par plage payante, inutile pour 96 cases |
| 3. CDK Table | base officielle | une abstraction pour peu de gain |

Raison : 8 lignes sur 12 colonnes, aucun besoin de virtualiser (rien n'a été mesuré qui le justifie).

## Style : Tailwind

**Choix de l'assistant, accepté par l'utilisateur « si c'est pertinent ».** Tailwind v4 : la palette de la maquette
(`#0A0C0F`, `#12151A`, `#232830`, `#E7E9EC`, hausse `#5AB0FF`, baisse `#FF9F43`, sélection `#B4A5FF`) devient des
variables de thème, les polices Geist et Geist Mono sont chargées depuis des paquets npm (pas de CDN). Contre : gabarits plus chargés en classes. Les
couleurs d'intensité sont des classes fixes (pas de valeurs construites à l'exécution).

## Tests

- Fonctions pures testées seules : formats, étiquettes de période, groupe d'une ligne, intensité par granularité.
- Composants avec une **vraie réponse de l'API** (NFLX, enregistrée dans un fichier de test) : une grille de 8 lignes
  et 12 colonnes, `*` sur la période partielle, bandeau d'avertissements, état d'erreur et d'absence d'action.
- Thème : le système donne le thème de départ, le bouton bascule l'attribut `data-theme`, le choix survit à un
  rechargement.
- Touches 1 à 5 : changent la granularité et relancent l'appel avec le bon paramètre.
- Test du contrat de types (ci-dessus).

Preuve sur données réelles : l'écran lancé avec l'API sur la base de développement montre pour NFLX en mensuel les mêmes
valeurs que `python -m meridian.matrix NFLX`.

## Décisions à consigner

`D24` : grille à la main et Tailwind. `D25` : types de l'écran générés depuis le contrat OpenAPI.

## Laissé à l'implémentation

Noms des composants et des fichiers, version exacte de Tailwind et de l'outil de génération, scripts `npm`, mise en
page responsive au-delà de la largeur de la maquette (1440 px).
