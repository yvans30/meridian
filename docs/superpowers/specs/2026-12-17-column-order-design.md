# Sens de lecture de la matrice (design court)

## Intention

Le sens actuel (la plus ancienne à gauche, la plus récente à droite) reste celui par défaut, plus intuitif pour glisser
une sélection. Chacun peut préférer lire d'abord le plus récent, donc un bouton bascule le sens et le choix est
conservé.

## Objectifs

- Sens par défaut : **plus ancien à gauche**, comme aujourd'hui.
- Bouton dans la barre d'outils, à côté du thème ; choix conservé dans `localStorage` comme le thème. Stockage
  bloqué : le choix ne survit pas au rechargement, sans erreur.
- Le panneau « Period detail » reste chronologique (avant → après) quel que soit le sens.

## Hors périmètre

- Aucun changement de l'API ni de la base : elle reste de la plus ancienne à la plus récente.
- Position de défilement de la grille.

## Approches

| | Approche | Compromis |
|---|---|---|
| A | **Inverser les données dans Angular** (retenue) | rien à changer côté serveur ; il faut traduire les indices à un seul endroit |
| B | Inverser par CSS (`direction: rtl`) | court, mais la colonne des métriques passe à droite et l'ordre au clavier ne suit plus l'ordre visuel |
| C | Paramètre `order` dans l'API | change le schéma de l'API pour un choix purement visuel |

Choix de l'utilisateur : approche A.

## Design

- **`OrderService`** (comme `ThemeService`) : signal `order` (`'oldest-first'` par défaut, ou `'newest-first'`),
  `toggle()`, clé `meridian-order`.
- **`MatrixGrid`** : un `computed` produit la vue affichée, avec `periods` et chaque `row.values` dans le sens choisi.
  Les indices de colonne sont ceux de cette vue ; la sélection travaille donc sur la vue.
- **Résumé** : à la fin du glissé, `from` = début de la période la plus ancienne de la plage, `to` = fin de la plus
  récente, calculés sur les dates et non sur la position.
- **Changement de sens** : la sélection est effacée, comme au changement d'actif ou de granularité (`context` de
  `SelectionService` inclut le sens).
- **Bouton** : libellé « Plus récent à gauche » / « Plus ancien à gauche » (le sens actuellement affiché), avec
  `aria-pressed` vrai quand le plus récent est à gauche.
- La période partielle (`*`) suit sa période.

## Tests (d'abord)

Sens par défaut ; inversion des en-têtes et des valeurs alignées ; glissé dans les deux sens appelant le résumé avec les
mêmes `from`/`to` ; sélection effacée au changement ; persistance ; stockage bloqué.
