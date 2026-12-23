# Charte visuelle — Meridian

Prolonge `frontend/src/styles/theme.css` et `docs/reference/design-canvas.md` (direction A « Financial OS »). Aucun
token existant n'est modifié. Les ratios de contraste ci-dessous sont calculés (formule WCAG 2.x, luminance relative
sRGB), pas estimés. Les ajouts sont dans `docs/brand/brand-tokens.css`.

## 1. Principes

| Principe | Règle concrète |
|---|---|
| Calme | Un seul élément saturé par zone visible. Le reste est neutre (surface, panneau, filet, encre). Aucun aplat de couleur hors heatmap et sélection. |
| Simple | Hiérarchie par la taille et la luminosité du texte, pas par la couleur ni le gras. Trois niveaux de texte : `ink`, `muted`, `faint`. |
| Premium | Peu de choses, bien alignées : grille de 4 px, filets de 1 px, pas d'ombre sauf pour ce qui flotte, pas de dégradé, pas de bordure double. |
| Précis | Chiffres en Geist Mono, tabulaires, alignés à droite. Une unité et un nombre de décimales par métrique, jamais variables. |
| Descriptif | Aucune couleur ne dit « bon » ou « mauvais ». Le bleu et l'orange décrivent un sens de variation, rien d'autre. Pas de ton injonctif dans les libellés. |
| Daltonisme | Le sens de variation passe aussi par le signe (+/−), jamais par la teinte seule. Hausse bleu, baisse orange, jamais rouge/vert. |

## 2. Palette

Rôles. Chaque couleur a un rôle unique ; on ne détourne pas un rôle pour décorer.

| Rôle | Token | Sombre | Clair | Usage |
|---|---|---|---|---|
| Fond d'application | `--surface` | `#0a0c0f` | `#f6f7f9` | Arrière-plan, zone de la matrice |
| Panneau | `--panel` | `#12151a` | `#ffffff` | Cartes, panneau Period detail, en-têtes |
| Élevé (nouveau) | `--panel-raised` | `#181c22` | `#ffffff` | Menus, infobulles, popovers uniquement |
| Filet | `--line` | `#232830` | `#e1e4e9` | Séparateurs de lignes, cadres de panneau |
| Filet fort (nouveau) | `--line-strong` | `#5f6877` | `#7a8494` | Bordure de contrôle interactif (champ, bouton secondaire) |
| Encre | `--ink` | `#e7e9ec` | `#14181e` | Texte principal, valeurs |
| Discret | `--muted` | `#8a93a1` | `#5b6472` | Libellés, unités, texte secondaire |
| Très discret (nouveau) | `--faint` | `#4d5562` | `#9aa3b0` | Décoratif et désactivé uniquement, jamais d'information utile |
| Hausse | `--up-ink` / `--heat-*-up` | `#9fcfff` / `#5ab0ff` | `#1a5fb4` / `#1f6fd1` | Texte de variation positive, heatmap |
| Baisse | `--down-ink` / `--heat-*-down` | `#ffc08a` / `#ff9f43` | `#a24d05` / `#b35508` | Texte de variation négative, heatmap |
| Sélection | `--selection`, `--select-bg` | `#b4a5ff` | `#6d4fd6` | Période choisie, focus, rien d'autre |
| Avertissement | `--warn-ink`, `--warn-bg` | `#ffd166` / `#17140b` | `#6b4700` / `#fff4d6` | Données estimées, révisées, manquantes |
| Marque (nouveau, optionnel) | `--brand` | `#5ad1b4` | `#0b6b5f` | Voir plus bas |

### Contrastes texte / fond (WCAG)

Seuils : 4,5 pour le texte normal (AA), 3 pour le texte large et les composants d'interface.

| Paire | Sombre / surface | Sombre / panneau | Clair / surface | Clair / panneau |
|---|---|---|---|---|
| `ink` | 16,10 | 15,04 | 16,61 | 17,81 |
| `muted` | 6,31 | 5,90 | 5,58 | 5,98 |
| `up-ink` | 11,98 | 11,19 | 5,87 | 6,29 |
| `down-ink` | 12,27 | 11,46 | 5,44 | 5,83 |
| `selection` | 9,11 | 8,51 | 5,24 | 5,62 |
| `warn-ink` sur `warn-bg` | 12,76 | | 7,58 | |
| `brand` | 10,46 (surface) | 9,77 | 5,97 | 6,40 |

Toutes passent AA (4,5) pour le texte, dans les deux thèmes. Le plus faible est `muted` clair sur surface (5,58) et
`down-ink` clair sur surface (5,44).

Autres paires calculées :

| Paire | Ratio | Verdict |
|---|---|---|
| Blanc (`on-strong`) sur `heat-strong-up` clair `#1f6fd1` | 4,94 | AA |
| Blanc sur `heat-strong-down` clair `#b35508` | 4,98 | AA |
| `ink` sur heat-strong-up sombre (48 % sur panneau, `#355f88`) | 5,49 | AA |
| `ink` sur heat-strong-down sombre (`#84572e`) | 5,10 | AA |
| Blanc sur les mêmes aplats sombres | 6,68 / 6,21 | AA |
| `up` `#5ab0ff` / `down` `#ff9f43` sur surface sombre (graphiques, icônes) | 8,48 / 9,60 | AA, et 3:1 composant |
| `up` `#1f6fd1` / `down` `#b35508` sur surface claire | 4,61 / 4,64 | AA, et 3:1 composant |
| `line-strong` (nouveau) sur surface / panneau / raised, sombre | 3,48 / 3,25 / 3,04 | 3:1 composant |
| `line-strong` clair sur surface / panneau | 3,53 / 3,78 | 3:1 composant |
| `focus-ring` sur panneau, sombre / clair | 8,51 / 5,62 | 3:1 composant |
| `faint` sombre sur surface / panneau | 2,60 / 2,43 | Volontairement sous 3 : décoratif seulement |
| `faint` clair sur surface / panneau | 2,38 / 2,55 | Idem |

Constats à connaître :

- `--line` fait 1,32:1 (sombre) et 1,19:1 (clair) sur la surface. C'est un séparateur décoratif, pas une bordure de
  contrôle : WCAG 1.4.11 ne l'exige pas. Un contrôle interactif doit utiliser `--line-strong`, sinon sa limite n'est pas
  perçue.
- Les teintes `up`/`down` pleines (clair) sont à 4,6:1 : suffisant en icône ou en trait de graphique, mais on garde
  `up-ink`/`down-ink` pour le texte courant.
- Hausse et baisse sont à ~180° de teinte (209° et 29°) et de luminance proche : elles se distinguent surtout par la
  teinte. D'où la règle : toujours doubler par le signe ou une flèche textuelle, jamais par la couleur seule.

### Couleur de marque : faut-il en ajouter une ?

Teintes déjà prises : bleu 209° (hausse), orange 29° (baisse), jaune ~40° (avertissement), violet 250° (sélection). Toute
nouvelle teinte entre en concurrence avec un sens déjà codé, dans un produit où la couleur porte de l'information.

Recommandation : **ne pas mettre de couleur de marque dans l'interface de données.** L'identité de l'application est
l'encre sur fond neutre ; c'est ce qui donne le calme. Le méridien (la ligne) suffit comme signature et se dessine en
`--ink`.

Pour les supports de marque (logo, page de présentation, icône d'application), on propose une couleur optionnelle :
un vert d'eau, **`--brand` sombre `#5ad1b4` (teinte 165°), clair `#0b6b5f` (172°)**. Raisons : à 40° ou plus de toute
autre teinte codée, hors du vert « gain » conventionnel (il est désaturé et tirant vers le cyan), et ni chaud ni violet.
Risque connu : en deutéranopie, un vert d'eau peut se rapprocher du bleu de hausse. D'où la règle d'emploi stricte :

- permis : logo (la ligne méridienne), icône, pages de marque, état de chargement de la marque ;
- interdit : texte, tableau, graphique, heatmap, bouton, lien, badge, tout élément qui porte un sens de données.

Si l'utilisateur préfère zéro risque, supprimer `--brand` ne casse rien : la marque vit alors en `--ink` seul.

## 3. Typographie

Geist (variable) pour l'interface, Geist Mono (400, 500) pour tout ce qui est chiffre, code et ticker.

| Rôle | Token | Taille | Graisse | Interligne | Police |
|---|---|---|---|---|---|
| Micro (étiquette de groupe) | `--text-2xs` | 11 px | 500 | 1,3 | Geist, majuscules, +0,06em |
| Légende, unité | `--text-xs` | 12 px | 400 | 1,4 | Geist |
| Cellule, ligne dense | `--text-sm` | 13 px | 400 | 1,4 | Geist Mono pour les valeurs |
| Corps (défaut) | `--text-base` | 14 px | 400 | 1,5 | Geist |
| Titre de panneau | `--text-lg` | 16 px | 500 | 1,4 | Geist |
| Valeur clé | `--text-xl` | 20 px | 500 | 1,2 | Geist Mono |
| Titre de page | `--text-2xl` | 28 px | 500 | 1,2 | Geist |
| Affichage (marque, page vide) | `--text-display` | 40 px | 500 | 1,1 | Geist, −0,02em |

Règles :

- Deux graisses d'interface seulement : 400 et 500. Pas de gras 600+ : c'est ce qui sépare le premium du « trading ».
- Chiffres : `font-variant-numeric: tabular-nums` partout, y compris en Geist (les valeurs en Geist Mono le sont déjà).
  Alignement à droite dans les colonnes, séparateur de milliers fin, signe `−` typographique (U+2212) et non `-`.
- Casse : phrase (majuscule initiale seule) pour titres, boutons et libellés. Majuscules réservées aux étiquettes de
  groupe (Performance, Fundamentals, ...) en `--text-2xs`. Tickers en majuscules. Jamais de titre tout en majuscules.
- Pas d'italique, sauf pour une valeur estimée si le motif d'avertissement ne suffit pas.
- Longueur de ligne de texte courant : 60 à 75 caractères au plus.
- Ton des libellés : constats (« Marge brute : 74 % »), jamais d'injonction ni de qualificatif (« excellent », « fort »).

## 4. Espacement, rayons, filets, élévation

- **Espacement** : grille de 4 px. Échelle `--space-1..7` = 4, 8, 12, 16, 24, 32, 48. Densité de la matrice : cellule
  à `--space-2` verticalement, `--space-3` horizontalement ; panneau à `--space-4` à `--space-5`.
- **Rayons** : `--radius-sm` 4 px (cellules, puces), `--radius-md` 8 px (champs, boutons, cartes),
  `--radius-lg` 12 px (panneaux flottants, modales). La matrice elle-même est à angles droits : le rayon sert aux
  objets, pas à la grille.
- **Filets** : 1 px, `--line`. Pas de filet épais. Séparer par l'espace d'abord, le filet ensuite. Un contrôle interactif
  prend `--line-strong`. Un filet de sélection est la seule bordure de 2 px, en `--selection`.
- **Élévation** : par la surface, pas par l'ombre. Niveau 0 `--surface`, niveau 1 `--panel`, niveau 2
  `--panel-raised` plus `--shadow-pop` (menus, infobulles, popovers). En sombre l'ombre est surtout un liseré ; le
  niveau se lit à la luminosité. Pas d'autre ombre dans le produit.
- **Focus** : anneau 2 px `--focus-ring` à 2 px de décalage ; même teinte que la sélection, ce qui est cohérent (c'est
  « l'endroit où l'on se trouve »).

## 5. Mouvement

| Token | Durée | Usage |
|---|---|---|
| `--dur-instant` | 80 ms | Survol, changement de couleur de fond |
| `--dur-fast` | 140 ms | Apparition d'infobulle, bascule d'état de contrôle |
| `--dur-base` | 220 ms | Ouverture et fermeture du panneau Period detail, changement de granularité |
| `--dur-slow` | 360 ms | Transition de thème, entrée de page vide |

Courbes : `--ease-standard` `cubic-bezier(0.2, 0, 0, 1)` à l'entrée et pour tout déplacement ; `--ease-exit`
`cubic-bezier(0.4, 0, 1, 1)` à la sortie (une sortie dure moins longtemps qu'une entrée : 70 % de la durée).

S'anime : l'opacité, la translation du panneau (≤ 24 px), le fond de survol, la bande de sélection pendant le glissé
(suit le pointeur sans latence : aucune transition sur son suivi, seulement sur son apparition).

Ne s'anime pas : les valeurs numériques (pas de compteur qui défile : un chiffre est un fait, il apparaît tel quel),
les cellules de la heatmap lors d'un défilement, les graphiques au chargement (pas de tracé progressif), aucun rebond,
aucune oscillation. Les mises à jour de données apparaissent sans effet.

`prefers-reduced-motion: reduce` : toutes les durées passent à 0 ms sauf l'opacité à `--dur-instant`.

## 6. Usage de la marque

Les fichiers du logo sont dans `docs/brand/logo/` (produits à part). Cette section fixe des règles indépendantes de la
forme finale ; à confirmer une fois le logo livré.

- **Zone de protection** : un vide de tous côtés égal à la hauteur de la lettre « M » du logotype (ou, pour la marque
  seule, à la moitié de sa hauteur). Rien n'y entre : texte, bord de page, autre logo.
- **Tailles minimales** : marque seule 16 px de haut à l'écran (favicon compris, à vérifier lisible) ; logotype
  complet 80 px de large à l'écran, 20 mm à l'impression. En dessous, utiliser la marque seule.
- **Fonds autorisés** : `--surface` et `--panel` dans les deux thèmes, en version encre (`--ink` du thème). Version
  `--brand` uniquement sur `--surface` sombre (10,46:1) et sur `#f6f7f9` ou blanc (5,97:1 / 6,40:1). Toute autre
  couleur de fond ou toute photo : version monochrome blanc ou noir, avec un ratio d'au moins 4,5:1.
- **Interdits** : dégradé, ombre portée, contour, rotation, déformation, couleurs de hausse, baisse, avertissement ou
  sélection (le logo ne porte aucun sens de variation), placement sur la heatmap.
- **Mise en œuvre** : le logo utilise `currentColor` pour suivre le thème.

## 7. Correspondance avec les tokens existants et nouveaux tokens

### Existants (inchangés)

| Token CSS | Rôle de marque | Section |
|---|---|---|
| `--surface` | Fond d'application | 2 |
| `--panel` | Panneau, niveau 1 | 2, 4 |
| `--line` | Filet décoratif | 2, 4 |
| `--ink` | Texte principal, logo | 2, 6 |
| `--muted` | Texte secondaire | 2, 3 |
| `--up-ink`, `--down-ink` | Texte de variation | 2 |
| `--heat-{low,mid,strong}-{up,down}` | Heatmap uniquement | 2 |
| `--on-strong` | Texte sur aplat fort | 2 |
| `--selection`, `--select-bg` | Sélection de période | 2 |
| `--warn-ink`, `--warn-bg` | Avertissement de donnée | 2 |
| `--font-sans`, `--font-mono` | Geist, Geist Mono | 3 |

### Nouveaux (valeurs dans `docs/brand/brand-tokens.css`)

| Token | Sombre | Clair | Rôle |
|---|---|---|---|
| `--panel-raised` | `#181c22` | `#ffffff` | Niveau 2 (menus, infobulles) |
| `--line-strong` | `#5f6877` | `#7a8494` | Bordure de contrôle, 3:1 |
| `--faint` | `#4d5562` | `#9aa3b0` | Décoratif, désactivé |
| `--focus-ring` | `#b4a5ff` | `#6d4fd6` | Anneau de focus (= `--selection`) |
| `--shadow-pop` | `0 8px 24px rgba(0,0,0,.5), 0 0 0 1px #232830` | `0 8px 24px rgba(20,24,30,.12), 0 0 0 1px #e1e4e9` | Élément flottant |
| `--brand` | `#5ad1b4` | `#0b6b5f` | Marque seulement (optionnel) |
| `--on-brand` | `#0a0c0f` | `#ffffff` | Texte sur `--brand` (10,46 / 6,40) |
| `--text-2xs` à `--text-display` | 11, 12, 13, 14, 16, 20, 28, 40 px | idem | Échelle typographique |
| `--space-1` à `--space-7` | 4 à 48 px | idem | Espacement |
| `--radius-sm/md/lg` | 4 / 8 / 12 px | idem | Rayons |
| `--dur-instant/fast/base/slow` | 80 / 140 / 220 / 360 ms | idem | Durées |
| `--ease-standard`, `--ease-exit` | courbes ci-dessus | idem | Courbes |

Les tokens de taille, d'espacement, de rayon et de mouvement ne dépendent pas du thème : ils sont déclarés sous `:root`
dans le fichier CSS. Pour Tailwind, les exposer via `@theme inline` comme les couleurs existantes (hors de ce
livrable, `frontend/` n'est pas touché).
