# Charte visuelle — Meridian

Prolonge `frontend/src/styles/theme.css` et `docs/reference/design-canvas.md` (direction A « Financial OS »). Un seul
token existant change : `--warn-ink` (section 2). Les ratios de contraste ci-dessous sont calculés (formule WCAG 2.x,
luminance relative sRGB), pas estimés. Les ajouts sont dans `docs/brand/brand-tokens.css`.

## 1. Principes

| Principe | Règle concrète |
|---|---|
| Calme | Hors de la matrice, un seul élément saturé par zone visible ; le reste est neutre (surface, panneau, filet, encre). La heatmap est le contenu : elle est la seule exception, et la sélection reste l'élément le plus saturé de l'écran. |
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
| Avertissement | `--warn-ink`, `--warn-bg` | `#eadf5c` / `#17140b` | `#585000` / `#fff4d6` | Données estimées, révisées, manquantes (toujours avec un marqueur, voir plus bas) |

### Contrastes texte / fond (WCAG)

Seuils : 4,5 pour le texte normal (AA), 3 pour le texte large et les composants d'interface.

| Paire | Sombre / surface | Sombre / panneau | Clair / surface | Clair / panneau |
|---|---|---|---|---|
| `ink` | 16,10 | 15,04 | 16,61 | 17,81 |
| `muted` | 6,31 | 5,90 | 5,58 | 5,98 |
| `up-ink` | 11,98 | 11,19 | 5,87 | 6,29 |
| `down-ink` | 12,27 | 11,46 | 5,44 | 5,83 |
| `selection` | 9,11 | 8,51 | 5,24 | 5,62 |
| `warn-ink` sur `warn-bg` | 13,32 | | 7,48 | |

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
- `--warn-ink` a changé (`#ffd166` → `#eadf5c` en sombre, `#6b4700` → `#585000` en clair) : l'ancienne valeur était
  à 42°, à 14° seulement de `--down-ink` (28°), donc confondable. La nouvelle est à 55°, soit 27° d'écart. C'est encore
  proche : un avertissement porte donc toujours un marqueur (`*` ou `~`, trait pointillé, icône), jamais la teinte seule.
- Hausse et baisse sont à ~180° de teinte (209° et 29°) et de luminance proche : elles se distinguent surtout par la
  teinte. D'où la règle : toujours doubler par le signe ou une flèche textuelle, jamais par la couleur seule.

### Couleur de marque

Décision (D37) : **pas de couleur de marque en plus.** Les teintes sont déjà codées (bleu hausse, orange baisse, jaune
avertissement, violet sélection) et une teinte de plus entrerait en concurrence avec l'une d'elles. La marque est l'encre
sur fond neutre avec un seul accent : le violet de la ligne méridienne, qui est aussi la couleur de « ce que vous avez
choisi ». Le vert d'eau `--brand` proposé au départ est supprimé.

Conséquence : la ligne du logo et la bande de sélection partagent la même couleur. Le logo ne s'affiche donc jamais
sur la heatmap ni accolé à un élément sélectionné.

## 3. Typographie

Geist (variable) pour l'interface, Geist Mono (400, 500) pour tout ce qui est chiffre, code et ticker.

| Rôle | Token | Taille | Graisse | Interligne | Police |
|---|---|---|---|---|---|
| Micro (étiquette de groupe) | `--text-2xs` | 11 px | 500 | 1,3 | Geist, majuscules, +0,06em |
| Cellule dense, unité, légende | `--text-sm` | 13 px | 400 | 1,4 | Geist Mono pour les valeurs |
| Corps (défaut) | `--text-base` | 14 px | 400 | 1,5 | Geist |
| Titre de panneau | `--text-lg` | 16 px | 500 | 1,4 | Geist |
| Valeur clé | `--text-xl` | 20 px | 500 | 1,2 | Geist Mono |
| Titre de page | `--text-2xl` | 28 px | 500 | 1,2 | Geist |
| Affichage (marque, page vide) | `--text-display` | 40 px | 500 | 1,1 | Geist, −0,02em |

Règles :

- Échelle : 11 / 13 / 14 / 16 / 20 / 28 / 40. Les tailles voisines ne se mélangent pas dans un même contexte : 11 px
  seulement pour les étiquettes en majuscules, 13 px seulement pour les cellules denses et les unités, 14 px partout ailleurs.
- Deux graisses d'interface seulement : 400 et 500. Pas de gras 600+ : c'est ce qui sépare le premium du « trading ».
- Chiffres : `font-variant-numeric: tabular-nums` partout, y compris en Geist (les valeurs en Geist Mono le sont déjà).
  Alignement à droite dans les colonnes, séparateur de milliers fin, signe `−` typographique (U+2212) et non `-`.
- Casse : phrase (majuscule initiale seule) pour titres, boutons et libellés. Majuscules réservées aux étiquettes de
  groupe (Performance, Fundamentals, ...) en `--text-2xs`. Tickers en majuscules. Jamais de titre tout en majuscules.
- Pas d'italique, sauf pour une valeur estimée si le motif d'avertissement ne suffit pas.
- Longueur de ligne de texte courant : 60 à 75 caractères au plus.
- Ton des libellés : constats (« Marge brute : 74 % »), jamais d'injonction ni de qualificatif (« excellent », « fort »).

## 4. Espacement, rayons, filets, élévation

- **Espacement** : grille de 4 px. Échelle `--space-1..7` = 4, 8, 12, 16, 24, 32, 48. Panneau à `--space-4` à
  `--space-5`. Hauteur des lignes de la matrice : `--row-h` 32 px (confort, défaut) et `--row-h-compact` 28 px ; les lignes
  actuelles (environ 34 px) sont trop aérées pour une matrice dense. Marge horizontale de cellule `--space-3`.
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

Fichiers : `docs/brand/logo/final/` (piste A, décision D37). Règles minimales, à étoffer quand un support externe existe.

- **Tailles minimales** : symbole seul 16 px de haut à l'écran (il se tasse en bandes à cette taille : préférer 24 px
  quand c'est possible) ; lockup 80 px de large. En dessous, symbole seul.
- **Fonds** : `symbol-dark` et `lockup-dark` sur `--surface` sombre, `symbol-light` et `lockup-light` sur `--surface`
  claire, versions monochromes (`currentColor`) sur tout autre fond avec un contraste d'au moins 4,5:1.
- **Interdits** : dégradé, ombre portée, contour, rotation, déformation, bleu ou orange dans le logo (le logo ne porte
  aucun sens de variation), placement sur la heatmap.
- **Mise en œuvre** : les versions monochromes utilisent `currentColor` pour suivre le thème.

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
| `--warn-ink` (modifié), `--warn-bg` | Avertissement de donnée | 2 |
| `--font-sans`, `--font-mono` | Geist, Geist Mono | 3 |

### Nouveaux (valeurs dans `docs/brand/brand-tokens.css`)

| Token | Sombre | Clair | Rôle |
|---|---|---|---|
| `--panel-raised` | `#181c22` | `#ffffff` | Niveau 2 (menus, infobulles) |
| `--line-strong` | `#5f6877` | `#7a8494` | Bordure de contrôle, 3:1 |
| `--faint` | `#4d5562` | `#9aa3b0` | Décoratif, désactivé |
| `--focus-ring` | `#b4a5ff` | `#6d4fd6` | Anneau de focus (= `--selection`) |
| `--shadow-pop` | `0 8px 24px rgba(0,0,0,.5), 0 0 0 1px #232830` | `0 8px 24px rgba(20,24,30,.12), 0 0 0 1px #e1e4e9` | Élément flottant |
| `--warn-ink` (remplace l'existant) | `#eadf5c` | `#585000` | Avertissement, séparé de `--down-ink` |
| `--text-2xs` à `--text-display` | 11, 13, 14, 16, 20, 28, 40 px | idem | Échelle typographique |
| `--row-h`, `--row-h-compact` | 32 / 28 px | idem | Hauteur de ligne de la matrice |
| `--space-1` à `--space-7` | 4 à 48 px | idem | Espacement |
| `--radius-sm/md/lg` | 4 / 8 / 12 px | idem | Rayons |
| `--dur-instant/fast/base/slow` | 80 / 140 / 220 / 360 ms | idem | Durées |
| `--ease-standard`, `--ease-exit` | courbes ci-dessus | idem | Courbes |

Les tokens de taille, d'espacement, de rayon et de mouvement ne dépendent pas du thème : ils sont déclarés sous `:root`
dans le fichier CSS. Pour Tailwind, les exposer via `@theme inline` comme les couleurs existantes (hors de ce
livrable, `frontend/` n'est pas touché).

## 8. Application dense

### États

| État | Traitement |
|---|---|
| Repos | Fond `--surface` ou `--panel`, texte `--ink` ou `--muted` |
| Survol | Fond `--panel-raised` à `--dur-instant`, jamais de couleur de donnée |
| Sélectionné | `--select-bg` et filet 2 px `--selection` (seule bordure de 2 px) |
| Focus clavier | Anneau 2 px `--focus-ring`, décalage 2 px |
| Désactivé | Texte `--faint`, pas d'information utile |
| Chargement | Squelette : blocs `--line` aux dimensions de la valeur ; seule animation autorisée, un fondu d'opacité lent, supprimé sous `prefers-reduced-motion` |
| Vide | Une phrase factuelle et la cause connue (voir `voice.md`), sans illustration |
| Erreur | Texte `--ink` avec marqueur et action de reprise ; pas de plein écran rouge |
| Donnée manquante | `-` en `--muted` (rien n'a été publié ou la source n'a pas de valeur) |
| Estimée ou révisée | `*` ou `~` en `--warn-ink`, trait pointillé sous la valeur, date de la source au survol |

Une cellule vide ne se confond pas avec « inchangé » : le produit sait distinguer pas de donnée, pas encore publié et
inchangé (modèle bitemporel), l'écran doit le montrer.

### Graphiques et sparklines

- Trait 1,5 px, sans remplissage ni dégradé. Neutre en `--ink` ou `--muted` ; bleu et orange seulement pour une
  variation, jamais pour décorer.
- Axes et repères en `--muted`, 1 px. Pas de grille sauf repère de période. Pas de tracé progressif au chargement.
- Une sparkline de cellule n'a ni axe ni légende ; sa valeur est dans la cellule.
- Placer côte à côte deux séries n'affirme aucun lien : aucune corrélation affichée, aucune légende causale.

### Icônes

Grille 24 px, trait 1,5 px, extrémités arrondies, en `--ink` ou `--muted`. Une icône ne porte jamais seule un sens de
variation. Le jeu précis est à choisir à l'implémentation (une seule famille).
