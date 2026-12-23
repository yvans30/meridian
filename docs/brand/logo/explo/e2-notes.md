# Exploration e2 — la silhouette d'abord

Cinq formes dessinées d'abord en noir seul (fichiers `-mono.svg`, une couleur, `currentColor`), puis colorées (`-symbol.svg`, tuile sombre rx 12, encre `#e7e9ec`, violet `#b4a5ff` en seul accent). Rien de ce qui a déjà été écarté n'est repris : pas de grille, pas de M traversé d'une barre, pas de cadran, pas de fenêtre à crochets, pas de méridiens elliptiques.

Tests faits pour chaque piste : rendu `qlmanage` à 16, 32 et 512 px, symbole sur fond sombre, silhouette noire sur fond clair `#f6f7f9`, agrandissement des PNG 16 et 32 px sans lissage, puis relecture. Le SVG est valide (`xmllint`) pour les dix fichiers.

## e2-2 — deux n qui se chevauchent (recommandée)

- **L'idée** : un « m » est un « n » posé sur un autre « n », et la jambe qu'ils partagent, c'est la méridienne ; là où les deux arches se croisent apparaît une pointe d'ogive, la coupe.
- **Ce que ça dit** : deux mondes (l'actif, ce qui l'entoure) qui se recoupent à un instant. L'initiale est lisible sans l'écrire en capitale.
- **Silhouette** : un m massif à arches rondes avec, dans le pilier central, une ogive fine. Une seule masse. Symétrique, aucune asymétrie nécessaire (la sélection est le pilier violet).
- **Lectures involontaires** : arche, pont, tunnel, aqueduc, gothique (à la limite, un peu « église »). Une première version remplissait tout l'intersection en violet avec un pilier étroit : à 32 px elle se lisait comme une flèche vers le haut ; corrigée en élargissant le pilier à la largeur d'une jambe et en le faisant ressortir des arches (le sommet n'est plus qu'une pointe douce). Une variante avec une barre violette dans une fente sombre se lisait comme une jauge : écartée. Il reste une très légère impression de « crayon » sur le pilier violet à 32 px.
- **Tests** : 512 px excellent, la finesse de l'ogive en mono est un vrai détail de marque ; 32 px le m est net et le pilier violet tient ; 16 px le m tient, l'ogive disparaît (le filet de 1,4 unité fait 0,35 px), ce qui est voulu : on retombe sur un m plein. Silhouette noire sur fond clair : reconnaissable tout de suite.
- **Limite** : le détail qui rend la marque retenable (la pointe) n'existe qu'à grande taille.

## e2-1 — monolithe M

- **L'idée** : un bloc plein dans lequel le M est creusé, et le sommet du V descend en fente jusqu'au bas.
- **Ce que ça dit** : solidité, lecture d'un seul tenant, une coupe verticale au centre du M.
- **Lectures involontaires** : M d'application générique, un peu « M de marque de logiciel » ; la fente centrale rappelle une fermeture éclair et le pied en « Y ». Pas de flèche, pas de graphique.
- **Tests** : 512 px lisible et massif ; 32 px le M tient, la fente violette est fine ; 16 px le M tient en silhouette (les contre-formes font 2 px), la fente disparaît. Le plus robuste des cinq.
- **Limite** : la plus sûre, la moins étonnante. Elle ressemble à ce que l'on voit déjà (bloc arrondi + lettre).

## e2-3 — clé papillon

- **L'idée** : deux blocs joints par une clé en « nœud papillon », comme deux planches réunies en menuiserie : l'actif et son entourage tenus ensemble à l'instant T.
- **Ce que ça dit** : liaison, assemblage artisanal. Pas de lettre.
- **Lectures involontaires** : un H (la clé et les deux blocs), une paire de parenthèses ou de « D », un nœud papillon. À 16 px les deux blocs reliés par la clé donnent un H plein. Les fins vides autour de la clé, trop étroits, donnent des filets irréguliers en mono.
- **Tests** : 512 px original mais chargé ; 32 px le violet ressort bien ; 16 px le détail est perdu, il reste un H.
- **Limite** : l'histoire est belle, la silhouette ne la raconte pas seule.

## e2-4 — cube coupé sur son arête

- **L'idée** : un cube vu par son arête avant ; la fente entre les deux faces est la méridienne, la face du dessus est le troisième bloc.
- **Ce que ça dit** : volume, rigueur, lecture sous plusieurs faces.
- **Lectures involontaires** : cube, colis, bloc de chaîne (adjacent crypto, que la marque évite), logos de produits 3D connus. La silhouette est la plus reconnaissable des cinq mais pour la mauvaise raison : elle se lit « cube » avant d'être Meridian.
- **Tests** : 512 px propre ; 32 px la fente violette est nette ; 16 px les filets de séparation disparaissent et c'est un hexagone noir (lecture « hexagone, alvéole »).
- **Limite** : peu distinctive, l'idée méridienne n'est qu'un trait entre deux faces.

## e2-5 — pôle à pôle

- **L'idée** : un méridien relie les pôles ; ici un bloc dont le haut et le bas sont creusés en V à l'axe, et un trait violet au col.
- **Ce que ça dit** : l'axe, deux moitiés qui se rejoignent.
- **Lectures involontaires** : nœud papillon, papillon, os, sablier couché, un « H » aminci. Les deux creux ressemblent aussi à un « M » au-dessus d'un « W » à petite taille.
- **Tests** : 512 px simple mais sans caractère ; 32 px le col violet est petit ; 16 px il reste un H noir.
- **Limite** : la plus faible, aucune forme qui se retienne.

## Classement honnête

1. **e2-2 (m par chevauchement)** : la seule dont la silhouette est à la fois reconnaissable et inattendue, avec une idée racontable en une phrase et un détail (l'ogive) qui n'apparaît que quand on regarde de près.
2. **e2-1 (monolithe M)** : solide et sûre, mais courante.
3. **e2-3 (clé papillon)** : la meilleure histoire sans lettre, mais la silhouette dit « H ».
4. **e2-4 (cube coupé)** : reconnaissable, mais pour de mauvaises raisons.
5. **e2-5 (pôle à pôle)** : à abandonner.

## Recommandation

Retenir e2-2 et la creuser : régler la largeur du pilier central par rapport aux jambes extérieures (10 contre 10 aujourd'hui, 6 avant), tester le pilier en violet plein contre en simple filet, et tester la tuile claire. Garder e2-1 en repli. Aucune des trois pistes sans lettre n'est au niveau : si une marque sans lettre est un critère dur, il faut une autre piste que celles-ci. Remarque de méthode : à 16 px le violet fin disparaît toujours, donc la marque doit tenir en silhouette seule, ce que e2-1 et e2-2 font.
