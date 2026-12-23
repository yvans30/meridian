# Écran matrice : lisibilité

_2026-12-23 · statut : approuvée (autonomie accordée par l'utilisateur) · ticket #16_

## Intention

Cinq relectures par profils (débutant, trader, analyste, macro, designer) butent sur les mêmes points : on ne sait pas
lire le gras et le gris sans légende, « reporté » se confond avec « absent », les dates disparaissent au défilement, les
définitions répètent le libellé, et les lignes de détail flottent sans lien avec leur montant. Ce ticket rend la grille
lisible sans rien changer aux chiffres.

## Décisions

| Sujet | Retenu | Écarté | Raison |
|---|---|---|---|
| Légende | une ligne au-dessus de la grille, visible dès qu'une cellule porte une marque | infobulle seule ; panneau d'aide | le débutant ne survole pas ; une ligne coûte peu de hauteur |
| Absent | « — » dans un nouveau jeton `--faint` (contraste ≥ 3 sur `--surface`), reporté garde `--muted` (≥ 4,5) | « = » ou cellules fusionnées | sépare les trois états sans casser la grille ni la sélection |
| En-tête | `thead` collant dans un conteneur à défilement (`overflow-auto`, hauteur bornée à la fenêtre) | en-tête répété par groupe | `sticky` ne colle qu'au conteneur qui défile |
| Détails | libellé des lignes `_yoy`/`_ttm`/marge en retrait (`pl-8`), texte plus petit | regroupement repliable par ligne | rattache la ligne sans nouvel état |
| Accessibilité | texte masqué `nouvelle valeur` / `valeur reportée` dans la cellule (`sr-only`) | `aria-label` sur la cellule (remplace le chiffre lu) | le lecteur d'écran lit le chiffre puis son état |
| Définitions | réécrites en langage courant, avec un exemple chiffré quand utile, sans jugement (« bon », « élevé ») | glossaire séparé | la définition reste au survol du libellé (D27) |

Légende (texte exact) : « **gras** : publié dans la colonne · gris : dernier chiffre connu, repris d'avant · — : aucune
donnée ».

## Hors périmètre

Sélection au clavier et téléphone (#11), langues (#12), mini-courbes, fusion des cellules répétées en quotidien (à revoir
après la vue annuelle), vue annuelle sur 12 mois (ticket suivant).

## Vérification

Tests Vitest : légende présente avec des fondamentaux, absente sans aucune marque ; « — » porte `text-faint` ; `thead`
`sticky` ; ligne `revenue_ttm` en retrait, `revenue` non ; texte `sr-only` par cellule marquée ; contraste de `--faint`
≥ 3 dans les deux thèmes. Pytest : descriptions de l'API (contrat de `test_api.py`), aucune ne contient « connu à la fin de
la période ». Rendu à regarder par l'utilisateur.
