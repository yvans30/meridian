# Écran de la matrice, livraison 2 : sélection et détail de la période

_2026-12-18 · statut : approuvée · ticket #10 · suite de `2026-12-17-matrix-screen-design.md`_

## Intention

Voir ce qui a changé sur une plage de colonnes : on glisse sur l'en-tête de la grille, un panneau s'ouvre à droite et
montre le rendement de la plage, celui du S&P 500, l'écart, et les valeurs macro avant et après. Les chiffres viennent
de `GET /assets/{ticker}/summary` ; l'écran ne calcule rien.

## Objectifs

- Sélectionner une plage de colonnes à la souris, sur l'en-tête.
- Afficher le résumé de la plage dans un panneau, en thème sombre et clair.
- Montrer le chargement, les erreurs et les avertissements du résumé.

## Hors périmètre

Téléphone et sélection tactile (ticket #11), français et anglais (ticket #12), rendement par colonne dans le panneau
(un seul chiffre pour la plage), événements et fondamentaux de la maquette (pas de données), réglage des bords de la
plage après coup, clavier pour sélectionner (à décider avec le ticket #11).

## Comportement

- **Pendant le glissé** : du bouton enfoncé sur un en-tête jusqu'à la colonne sous la souris, les colonnes de la plage
  (en-tête et cellules) sont allumées en direct, dans la couleur « sélection » de la maquette. Aucun appel à l'API.
  Si la souris sort de la grille, la plage s'arrête à la dernière colonne atteinte.
- **Au relâchement** : le panneau s'ouvre et demande le résumé de `from` = `start` de la première colonne à `to` = `end`
  de la dernière, quel que soit le sens du glissé. La sélection reste allumée.
- **Clic simple** sur un en-tête : sélectionne cette seule colonne.
- **Nouvelle sélection** : remplace la précédente. Une réponse plus ancienne que la dernière demande est ignorée.
- **Fermer** : Échap ou le bouton ✕ ; la sélection s'éteint. Changer d'action ou de granularité ferme aussi le
  panneau, car les colonnes ne sont plus les mêmes. Un rechargement de la grille (même action, même granularité)
  conserve la sélection.

```
                2026-04  2026-05  2026-06  2026-07 | Période : 2026-04 → 2026-07
  Clôture         ▓▓▓▓     ▓▓▓▓     ▓▓▓▓     ▓▓▓▓  |  Rendement     −27.63 %
  Rendement %     ▓▓▓▓     ▓▓▓▓     ▓▓▓▓     ▓▓▓▓  |  S&P 500       +17.27 %
  ...                                                |  Écart        −44.90 pts
                  (colonnes allumées)                |  Taux 10 ans   4.30 → 5.29
```

## Panneau

- **En-tête** : ticker, plage (`2026-04 → 2026-09`, étiquettes de la granularité courante), mention « partielle » si
  `partial`.
- **Performance** : rendement, S&P 500 et écart, avec les formats de la grille (`+` et `−` sur le rendement et l'écart,
  2 décimales ; écart en points, 2 décimales dans le panneau, 1 dans la grille). Valeur absente : `—`.
- **Macro** : une ligne par entrée de `macro`, dans l'ordre de l'API : `label`, `before → after`, avec les formats de
  l'unité. Valeur absente : `—`.
- **Avertissements** : ceux du résumé, dans le même bandeau que la grille.
- **États** : chargement (chiffres précédents grisés, « Chargement… » si aucun), erreur (le `detail` de l'API, comme la
  grille), jamais l'ancien résumé d'une autre plage sous une erreur.
- **Mise en page** : colonne à droite en classes Tailwind responsives, sans largeur codée en dur dans les composants
  (le téléphone viendra au ticket #11). Couleurs par les variables de thème ; contraste testé comme pour la grille.

## Architecture

- `SelectionService` (signals) : plage `{ first: number; last: number } | null` en indices de colonnes, état du glissé,
  `begin(i)`, `extend(i)`, `end()`, `clear()`. Efface la plage quand l'action ou la granularité change.
- `SummaryService` : appelle `GET /api/assets/{ticker}/summary?from&to` à chaque plage validée, avec la règle « la
  dernière demande gagne » du `MatrixService` ; mêmes états `loading | error | ready` et dernier résumé gardé.
- `PeriodPanel` : le panneau. `MatrixGrid` : écoute `mousedown`, `mouseenter`, `mouseup` sur les en-têtes, ajoute la
  classe de sélection. `format.ts` réutilisé tel quel ; une fonction pure `rangeLabel` pour l'intitulé de la plage.
- Types de `SummaryOut` déjà générés (D25) ; la fixture de test est la réponse enregistrée de l'API réelle.

## Approches envisagées

| Approche | Pour | Contre |
|---|---|---|
| **Sélection en indices dans un service, résumé demandé au relâchement** (retenue) | simple à tester ; pas de rafale de requêtes ; réutilise le schéma du `MatrixService` | un seul geste (glisser) |
| Résumé demandé pendant le glissé (aperçu en direct) | retour immédiat | une requête par colonne traversée, annulées ; plus de cas à tester |
| Sélection en dates dans l'URL | partageable | routage hors périmètre ; inutile sans partage |

## Tests

- Fonctions pures : intitulé de plage (une colonne, plusieurs, sens inverse).
- `SelectionService` : glissé dans les deux sens, clic simple, sortie de la grille, effacement au changement d'action ou
  de granularité, conservation au rechargement.
- `SummaryService` : bonne URL (`from` de la première, `to` de la dernière), réponse lente ignorée, erreur en `detail`.
- Écran : classes de sélection en direct, panneau ouvert au relâchement avec les chiffres de la fixture NFLX
  (−27.63, +17.27, −44.90, 4.30 → 5.29), Échap et ✕, erreur sans ancien résumé, valeurs absentes en `—`, contraste du
  panneau dans les deux thèmes.
- Preuve réelle : NFLX, avril → septembre 2026, comparé à `curl …/summary` ; panneau lu dans les deux thèmes.

## Décisions à consigner

D26 : sélection par glissé sur l'en-tête, résumé demandé au relâchement (alternatives du tableau ci-dessus).

## Laissé à l'implémentation

Teinte exacte de la sélection dans le thème clair (contrainte : contraste testé), libellé des états, largeur du panneau.
