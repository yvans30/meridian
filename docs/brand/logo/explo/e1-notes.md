# Angle E1 — le trait dans un cadre fermé

Cinq constructions du même principe : une forme fermée (le contexte) et un seul trait méridien. Violet `#b4a5ff` seul accent, encre `#e7e9ec`, fond `#0a0c0f`. Chaque piste a un `e1-N-symbol.svg` (tuile 64x64, rx 12) et un `e1-N-mono.svg` (`currentColor`, sans fond). Tous les fichiers passent `xmllint`.

Déjà rejeté et non refait : M + barre (C), grille de cellules (A), cadran/soleil (B), anneau + trait (power), méridiens elliptiques (N5), deux crochets de part et d'autre d'une barre (N4, voir E1-2 plus bas).

## E1-1 — la pierre fendue

- Idée : un bloc d'encre plein, percé d'une fente verticale violette.
- Ce que ça dit : le contexte est un bloc compact, la méridienne est ce qui le traverse. Sobre, calme.
- Lectures involontaires : interrupteur / bouton « I/O », haut-parleur de téléphone, et surtout bouton power (carré + trait). C'est le défaut rédhibitoire.
- Tests : tient à 16 px (grosse masse), silhouette noire lisible (fente en négatif). Mais la fente de 7/64 fait environ 1,7 px à 16 px, juste.
- Personnalité : faible, c'est l'icône la plus générique des cinq.

## E1-2 — le cadre piqué

- Idée : un cadre paysage fermé par deux crochets, que le trait violet traverse en débordant en haut et en bas.
- Ce que ça dit : la coupe qui traverse la matrice, au-delà de son cadre. Le trait est le seul élément en couleur. C'est la lecture la plus fidèle au produit.
- Lectures involontaires : curseur de texte / I-beam entre crochets (`[|]`), symbole de code ou de comparaison. Aucune lecture de hausse : le cadre est large et horizontal.
- Tests : 512 et 32 px très bons. À 16 px les crochets deviennent deux petits traits mais le trait central reste net ; la silhouette noire seule garde l'idée. Sur fond clair correct.
- Réserve : proche de N4 (crochets + barre). La différence : cadre paysage fermé aux angles arrondis et trait qui déborde des deux côtés, mais la parenté est réelle.

## E1-3 — l'arche et son trait

- Idée : une arche ouverte en bas, et sous elle un trait violet qui se tient debout sans la toucher.
- Ce que ça dit : un m minuscule, fait de deux piliers et d'un trait central. L'arche est le contexte, ouvert vers la lecture ; le trait est le repère. Seule piste où la lettre apporte quelque chose : la silhouette est nommable (« l'arche »).
- Lectures involontaires : un « n » ou un « m » (voulu), un aimant ou un fer à cheval, un tunnel. Un peu d'architecture (porte, arc), à la limite de l'institution bancaire sans la colonnade. Le trait central plus court évite l'impression de pilier.
- Tests : la plus belle à 512 et 32 px. À 16 px l'arche (trait de 7) reste lisible, le trait violet est fin. Silhouette noire nette. Le cadre n'est pas fermé : c'est une entorse à l'angle, assumée (cadre ouvert d'un côté).
- Asymétrie : aucune. Équilibre vertical/horizontal correct grâce à l'arc.

## E1-4 — deux cadres, un seul traversé

- Idée : un cadre extérieur intact (le marché) autour d'un cadre intérieur (l'actif), que seul le trait traverse.
- Ce que ça dit : l'actif et ce qui l'entoure ; la méridienne coupe l'actif sans toucher l'enveloppe, comme une lecture à un instant T.
- Lectures involontaires : cadenas / coffre, bouton de lecture « pause » en miniature, cible (carrés concentriques, atténué par les angles carrés). Un peu chargé.
- Tests : correct à 512 et 32 px. À 16 px les deux cadres se tassent (filet extérieur de 4/64, environ 1 px) et l'intérieur devient une tache ; c'est la plus fragile. Silhouette noire lisible mais dense.
- Pour la sauver : version simplifiée à 16 px (un seul cadre).

## E1-5 — la pierre taillée fendue

- Idée : une forme octogonale étirée, coupée en deux par une fente qui laisse voir le fond ; la forme est entièrement violette.
- Ce que ça dit : un objet autonome et calme, la méridienne est le vide. C'est la seule piste sans trait « ajouté ».
- Lectures involontaires : deux tuiles côte à côte (vue partagée, panneaux), pause, livre ouvert. Une première version en hexagone pointu lisait « < > » donc flèches : abandonnée pour des flancs verticaux.
- Tests : la plus robuste à 16 px (deux grosses masses), silhouette noire très claire. Entièrement violette, elle sort du principe « violet seul accent » en le poussant à l'extrême : à valider avec la charte.
- Faiblesse : proche d'une icône de colonnes génériques (piste A) et un peu froide.

## Classement honnête

1. **E1-3 l'arche** : la plus mémorable (silhouette nommable), la seule avec une vraie personnalité, un m sans cliché, bonne à toutes les tailles. Réserve : cadre ouvert et risque « architecture ».
2. **E1-2 le cadre piqué** : la plus fidèle au concept et au produit, mais la plus proche de N4 et du curseur de texte.
3. **E1-5 la pierre fendue** : solide techniquement, mais générique et à tension avec la règle du seul accent violet.
4. **E1-4 deux cadres** : bonne idée narrative (actif vs environnement), mais lourde et fragile à 16 px.
5. **E1-1 la pierre percée** : lecture bouton power / interrupteur, à écarter.

## Recommandation

Retenir **E1-3** comme direction à approfondir (affiner l'épaisseur de l'arche pour 16 px, épaissir légèrement le trait violet, tester le lockup avec Geist). Garder **E1-2** en solution de repli ou comme motif d'interface (le cadre piqué comme sélecteur de période). Les tests ont été faits en rendu `qlmanage` (16, 32, 512 px), silhouette noire seule et sur fond `#f6f7f9`, relus à l'œil ; pas de test en navigateur.
