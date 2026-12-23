# Écran matrice sur téléphone (et au clavier)

_2026-12-23 · statut : approuvée (autonomie accordée par l'utilisateur) · ticket #11_

## Intention

Choisir une plage et lire son détail sans souris : au doigt sur un téléphone, au clavier sur un ordinateur. Le glissé à la
souris reste tel quel.

## Décisions

| Sujet | Retenu | Écarté | Raison |
|---|---|---|---|
| Geste | toucher une colonne de début (plage d'une colonne, détail affiché), puis une colonne de fin ; un 3e toucher recommence | glisser au doigt | le glissé au doigt fait défiler la grille horizontalement |
| Défilement | un toucher qui a bougé de plus de 10 px est un défilement, pas un choix | délai d'appui long | lent et peu découvrable |
| Souris émulée | `preventDefault` sur le `pointerdown` tactile : le navigateur n'émet pas ensuite `mousedown` | filtrer les événements souris | supprimer à la source est plus simple |
| Clavier | en-têtes de colonne focalisables (`tabindex=0`), Entrée ou Espace = même logique que le toucher | raccourcis dédiés | une seule logique, deux entrées |
| Panneau | sous `lg` (1024 px), feuille fixée en bas, 60 % de la hauteur au plus, défilante ; au-dessus, colonne de droite comme avant | modal plein écran | la grille reste visible au-dessus |

## Hors périmètre

Langues (#12), refonte de la barre d'outils (elle passe déjà à la ligne).

## Vérification

Tests Vitest : deux touchers (colonnes 4 et 9) demandent le résumé avril-septembre ; un toucher qui bouge ne choisit
rien ; Entrée sur deux en-têtes fait la même chose ; un 3e toucher repart d'une colonne ; le glissé souris inchangé ;
le panneau a la classe `fixed` et `lg:static`. Rendu sur un vrai téléphone : à regarder par l'utilisateur.
