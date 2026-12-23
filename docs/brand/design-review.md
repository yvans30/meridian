# Revue de design de la marque Meridian

Relecture indépendante, d'un designer à un confrère. Périmètre : `brief.md`, `visual-system.md`, `brand-tokens.css`,
`voice.md`, les trois pistes de logo (rendues en PNG et regardées) et `frontend/src/styles/theme.css`. Les constats sur le
logo viennent des SVG et de leur rendu ; la lisibilité à 16 px est jugée à la géométrie (non rendue en vrai).

## Verdict en bref

Le fond est sérieux : la charte est cohérente, les contrastes sont calculés, le refus de la couleur de marque dans les
données est le bon réflexe. Mais le logo n'est pas fini, deux points de la charte se contredisent, et la charte décrit une
marque plus qu'une application dense. La signature est correcte, pas premium.

## 1. Logo

### Classement

| Rang | Piste | Verdict |
|---|---|---|
| 1 | C, le M et la méridienne | Seule piste qui devient une marque. À retravailler (défauts ci-dessous). |
| 2 | A, la grille et la méridienne | Juste conceptuellement, mais c'est une icône « colonnes / mise en page ». |
| 3 | B, le cadran | À abandonner : cloche, balance ou compas, point en pince-épingle, rappel météo. |

### Piste C : défauts concrets

| Point | Constat | Correction |
|---|---|---|
| Épaisseurs | Trois valeurs : montants 8, V 6, ligne 5 (sur 64). La ligne, pourtant l'élément signature, est la plus fine. | Une seule épaisseur de trait (6) pour tout, ou la ligne légèrement plus forte que le reste, jamais plus faible. |
| Croisement | La ligne passe sur le sommet du V : le violet mange le point où le M devient un M. Lettre moins lisible, trait « parasite ». | Faire de la ligne le sommet du M : les deux branches du V s'arrêtent contre elle (jeu de 2 unités). La ligne cesse d'être un ajout. |
| Marges | Les montants sont à 7/64 du bord (11 %), la ligne à 2/64. | Une icône iOS demande environ 15 à 18 % de marge sur le glyphe. Rétrécir le M, garder la ligne qui dépasse, mais pas jusqu'au bord. |
| Proportions | M large (50 x 44) et très ouvert : on lit plutôt « M entre deux barres ». | Resserrer à environ 40 x 40, branches du V plus verticales. |
| Tuile | Le coin arrondi est cuit dans le SVG (rx 12 sur 64, soit 19 %). iOS applique son propre masque (22,4 %). | Livrer un carré plein 1024 sans coin pour l'icône d'appli, et le symbole nu pour le reste. |
| Mono | La ligne et le M ont la même couleur : le V et la ligne fusionnent et le M devient un « N » avec une barre. | Résolu par la correction « sommet ». Sinon, ligne en vide (jeu) autour du V. |
| Logotype | Un M dans le symbole, « Meridian » à côté : la lettre est dite deux fois. Texte non vectorisé. | Vectoriser. Si on garde le M, soit le symbole seul en en-tête compact, soit le lockup avec le mot, pas les deux à la suite. |

### Tests

| Contexte | A | B | C |
|---|---|---|---|
| Icône iOS 1024 | Passable, générique | Faible, ambiguë | Bonne si marges corrigées |
| Favicon 16 px | Mauvais : 6 cellules se tassent en bandes | Mauvais : arc fin, point écrasé | Correct : ligne ~1,2 px, M lisible en silhouette |
| En-tête sombre | Bon | Moyen | Bon |
| En-tête clair | Moyen : cellules à 62 % gris sale | Moyen | Bon avec `#6d4fd6` |
| Mono | Cellules à opacité : à redessiner pleines | Correct | Moyen tant que la ligne fusionne avec le V |

### Une 4e direction ?

Pas nécessaire. La piste C corrigée suffit. Si l'utilisateur veut une idée plus distinctive qu'une lettre, la seule
piste qui vaille d'être dessinée est la « colonne sélectionnée » : le geste du produit (glisser sur l'en-tête) rendu
comme une bande violette verticale arrondie qui traverse deux ou trois lignes de filets. À tester, pas à promettre.

## 2. Couleur

Ce que font les références : presque toutes ont une teinte signature unique (Revolut bleu et noir, N26 teal, Monzo corail,
Linear violet-bleu, Stripe violet) ou aucune (Trade Republic noir et blanc). Aucune n'en a deux. Dans les données, elles
évitent toutes de réutiliser la teinte de marque pour un sens.

| Question | Avis |
|---|---|
| Ligne violette | La garder. Le violet est la seule teinte non codée par les données : c'est donc déjà la couleur de la marque, et l'histoire « la ligne que l'on sélectionne » tient. |
| Vert d'eau `--brand` | Le supprimer. Deux couleurs non liées aux données, c'est une de trop. Il ajoute un risque (daltonisme, proche du bleu de hausse), n'apporte rien que le violet n'apporte déjà, et la charte s'interdit déjà de l'employer dans l'interface. |
| Lavande `#b4a5ff` | Pastel : en grand (icône, page de marque) il fait doux, voire « outil IA ». À essayer plus saturé sur l'icône (teinte 255°, `#8f7cff` environ, vérifier le contraste sur `#0a0c0f`) en gardant `#b4a5ff` pour la sélection. |
| Ambiguïté | Le logo en violet à côté d'une bande de sélection violette dans le même écran : acceptable, mais en-tête en encre avec ligne violette seulement, jamais le symbole entier en violet. |

## 3. Charte

### Solide

- Rôle unique par couleur, contrastes calculés et publiés, `--faint` assumé comme décoratif.
- Sens de variation doublé par le signe, bleu et orange (pas de rouge et vert), `line-strong` pour les contrôles.
- Élévation par la surface plutôt que par l'ombre, grille de 4 px, mouvement sobre (pas de compteur qui défile, bon réflexe
  pour des faits), `prefers-reduced-motion` traité.
- Refus de la couleur de marque dans l'interface de données.

### Incohérences à corriger

| Point | Problème |
|---|---|
| Avertissement et baisse | `--warn-ink` `#ffd166` (teinte ~42°) et `--down-ink` `#ffc08a` (~29°) : deux jaune-orangé clairs à 13° d'écart. La charte dit pourtant que chaque teinte est à 40° ou plus des autres. Sur une matrice, une cellule « estimée » et une cellule « baisse » seront confondues. Rendre l'avertissement non coloré (motif, icône, italique) ou le passer en neutre fort. |
| « Un seul élément saturé par zone » | Contredit par la heatmap, qui est un champ de cellules saturées. Reformuler : un seul accent hors heatmap. |
| Échelle de texte | 11, 12, 13, 14 : quatre tailles séparées de 1 px, illisibles comme niveaux. Fusionner 12 et 13 (3 niveaux : 11 micro, 13 dense, 14 corps). |
| Hauteur de ligne | Cellule : 13 px x 1,4 plus 2 x 8 px = ~34 px. Trop aéré pour une matrice métriques x temps qui doit montrer 40 lignes. Viser 28 px compact, 32 px confortable. |

### Deux graisses, base 14 px

Deux graisses : défendable et cohérent avec Geist. Mais Geist Mono 400 et 500 se distinguent peu à 13 px en sombre :
la hiérarchie des valeurs doit venir de la taille et de la luminosité (c'est ce que dit la charte), à vérifier en rendu.
Base 14 px : bonne pour une appli dense (Linear, Stripe sont à 13-14). L'argument « le gras fait trading » est exagéré :
c'est le vert-rouge et le clignotement qui font trading, pas la graisse 600.

### Ce qui manque pour une appli de données dense

| Manque | Pourquoi c'est prioritaire |
|---|---|
| Densité | Deux modes (compact 28 px, confortable 32 px), largeur de colonne, colonne de libellés et en-tête collants, alignement des unités. |
| Tableau d'états | Repos, survol, ligne active, cellule sélectionnée, cellule dans la bande, désactivé, chargement (squelette), erreur de cellule, donnée absente, estimée, révisée, période partielle. La voix les décrit, le visuel non. |
| Graphiques | Aucune spec : trait 1,5 px, une série en encre, comparaison en `muted`, bleu et orange réservés aux variations, axes, grille à `--line`, infobulle, sparkline de cellule. C'est le plus gros trou. |
| Iconographie | Un jeu unique (Lucide ou Phosphor), trait 1,5, 16 px, `currentColor`. Pas d'icônes décoratives. |
| Illustration | Aucune : les états vides sont typographiques. À écrire noir sur blanc dans la charte, cela évite d'en commander. |
| Squelette de chargement | Remplace le texte « Chargement… » dans la matrice (sans animation de compteur). |

Excessif pour le stade actuel : la zone de protection du logo, les règles d'impression (20 mm), le ratio 70 % pour la sortie
animée. Ce sont des règles de marque sans surface où les appliquer.

## 4. Voix et slogan

La voix est la meilleure partie du dossier : calme, datée, avec des avant / après concrets et un vocabulaire interdit
vérifiable. Un bon rapport annuel, pas un néo-banque. Risque : à force de précautions, elle sonne administrative. Deux
corrections : accepter une phrase d'accueil courte et humaine dans les états vides, et ne pas répéter l'avertissement
« pas de conseil » ailleurs que dans le pied de page et les pages de principes.

### La signature « Lire un actif à sa date. »

| Critère | Avis |
|---|---|
| Fond | Exacte et sobre. Le verbe « lire » est bon. |
| Forme | « À sa date » est équivoque (échéance ? date de naissance ?) et administratif. Elle décrit un mode d'emploi, pas un bénéfice. |
| EN | « Read an asset at its date » n'est pas de l'anglais idiomatique. |
| Premium | Non. Premium = court, rythmé, une idée. |

### Mon classement

| Rang | Slogan | Raison |
|---|---|---|
| 1 | Tout, au même instant. | Court, rythmé, dit la vraie promesse. Le « tout » vague est ancré par le nom et le produit. EN : "All of it, at the same moment." |
| 2 | Un actif, son monde, ce jour-là. | Dit le contexte, joli en FR. Le défaut est dans l'EN. |
| 3 | Lire un actif à sa date. | À garder pour la page « Principes » ou la description du dépôt. |
| 4 | Les faits, à la même heure. | « Heure » faux pour une granularité en années. |
| 5 | Voir sans être conseillé. | Défensive : à réserver à la page « Principes ». |
| 6 | Situez l'actif. | Impératif, contraire à la voix. |
| 7 | La coupe qui situe. | Équivoque, sans équivalent EN. |
| 8 | Midi pour la donnée. | Obscure. |

## 5. Les 5 changements à plus fort impact

| # | Changement | Pourquoi / comment |
|---|---|---|
| 1 | Finir la piste C : la ligne devient le sommet du M, une seule épaisseur de trait, marges d'icône à 15 %, carré plein pour iOS, texte vectorisé. Rendre à 16, 32 et 180 px avant de valider. | Sans cela, le logo (le premier objet vu) a un défaut visible en mono et en favicon. C'est l'élément qui fait ou défait le « premium ». |
| 2 | Trancher la couleur : violet seul, supprimer `--brand` et `--on-brand`, essayer un violet plus saturé pour l'icône. | Une teinte de marque, pas deux. Moins de règles à défendre et zéro risque de confusion avec le bleu de hausse. |
| 3 | Corriger la collision avertissement / baisse (`#ffd166` contre `#ffc08a`) et la règle « un seul élément saturé ». | Seule vraie faute d'accessibilité et de lisibilité des données de la charte, au cœur du produit (la matrice). |
| 4 | Ajouter la spec d'application dense : hauteurs de ligne (28 / 32), tableau d'états, spec des graphiques et sparklines, jeu d'icônes, squelettes. Fusionner 12 et 13 px. | C'est ce que l'interface consomme tous les jours ; aujourd'hui la charte est plus complète sur la marque que sur le produit. |
| 5 | Remplacer la signature par « Tout, au même instant. », garder « Lire un actif à sa date » comme descriptif, et réécrire la version EN. | Gain de premium à coût nul, cohérent avec le nom (le midi, le même instant pour tout). |
