# Pistes de logo — Meridian

Trois pistes, chacune en trois fichiers : `piste-x-symbol.svg` (marque seule, viewBox 64x64, sur tuile sombre), `piste-x-lockup.svg` (symbole + logotype, fond sombre) et `piste-x-mono.svg` (une seule couleur, `currentColor`, sans fond).

Couleurs : encre `#e7e9ec`, surface `#0a0c0f`, violet de sélection `#b4a5ff` pour la ligne méridienne. Ni bleu ni orange : le logo ne porte aucun sens de hausse ou de baisse. Le violet est déjà la couleur de « ce que l'on sélectionne », donc de la coupe verticale.

Logotype : `<text>` en Geist 500, espacement de lettres 1,5, repli `Helvetica Neue, Arial, sans-serif`. Il n'est pas vectorisé : sans Geist installé, le rendu change. À convertir en tracés une fois la piste choisie.

Les aperçus ont été rendus avec `qlmanage` (macOS) et relus à l'œil. La lisibilité à 16 px n'a été jugée que par la géométrie des traits (épaisseur de 5 sur 64, soit environ 1,2 px à 16 px), pas testée en rendu réel.

## Piste A — la méridienne sur la matrice

Deux colonnes de cellules arrondies, séparées par une ligne verticale violette plus haute qu'elles.

- Idée : c'est le produit lui-même, une coupe verticale sur une grille métriques x temps.
- Ce que ça dit : précision, lecture simultanée, sobriété. Le plus littéral des trois.
- Faiblesses : la grille de 2 x 3 cellules ressemble à une icône générique de « colonnes » ou de « mise en page ». Peu mémorable seule. Les cellules sont à opacité réduite, donc ternes et dépendantes d'un fond sombre. À 16 px elles se tassent en bandes.

## Piste B — le cadran de midi

Un arc (la course du soleil), une ligne d'horizon, et la ligne méridienne descendant du point de midi.

- Idée : le méridien comme repère de lecture, le soleil au zénith.
- Ce que ça dit : le « point de référence », le calme, quelque chose d'astronomique, sans clichés financiers.
- Faiblesses : la plus ambiguë. Elle peut se lire comme une cloche, une balance ou un compas, et le point en haut évoque une épingle. Le lien avec les données n'est pas immédiat. Le dessin est le plus fragile à 16 px. Le soleil rappelle une icône de météo. Une première version avec un anneau ouvert a été écartée : elle ressemblait au bouton « power ».

## Piste C — le M construit sur la ligne

Un M fait de deux colonnes et d'une diagonale en V, traversé par la méridienne violette qui dépasse en haut et en bas.

- Idée : la lettre est faite des mêmes éléments que le produit (colonnes et ligne).
- Ce que ça dit : une marque, une signature, la plus « logo » des trois. Reconnaissable à toute taille, utilisable en favicon.
- Faiblesses : la ligne centrale traverse le V et alourdit le M ; elle peut se lire comme un trait parasite. Lien moins direct avec la matrice. La lettre seule est un procédé courant.

## Recommandation

La piste C. C'est la seule qui tient à 16 px en monochrome sans perdre son idée (la ligne dépasse du M, donc reste un signal même réduite), la seule qui nomme la marque par son initiale, et elle réutilise la ligne verticale que le produit affiche déjà. La A est la plus fidèle au produit mais la moins distinctive ; la B est la plus poétique mais la plus floue. Si la C est retenue, il reste à affiner l'épaisseur de la ligne centrale et à vectoriser le logotype. Dans l'interface, la ligne seule peut servir de motif décoratif tiré de la piste A.
