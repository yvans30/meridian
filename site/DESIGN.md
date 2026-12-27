# Brief de design de la page de présentation

Brief persistant pour toute (re)génération de `site/`. Pratique relevée sur des blogs et guides de développeurs
(2026) : un brief écrit à partir du produit réel plutôt que des adjectifs. Sources des recommandations en bas.

## Produit
Meridian : une matrice métriques × temps. La page doit **ressembler au produit** (lignes fines, mono, un seul accent).

## Tokens (valeurs exactes, copies de `frontend/src/styles/theme.css`)
Surface/panneau/ligne/encre/atténué/sélection : voir `assets/site.css`, bloc `tokens:*`. Accent unique : violet `--selection`.
Échelle de texte 11/13/14/16/20/28/40, deux graisses (400, 500), Geist + Geist Mono pour les chiffres.

## Signature visuelle
- Une **bande de granularités** (Jour · Semaine · **Mois** · Trimestre · Année) dont l'élément choisi prend le violet :
  c'est le geste du produit, pas un ornement.
- Les groupes de métriques s'affichent **comme des lignes de la matrice** (étiquette mono à gauche, contenu à droite,
  filets fins), pas comme des cartes.
- Mise en page asymétrique, alignée à gauche, capture réelle en pleine largeur. Pas de héros centré.

## Interdits (en plus de `docs/brand/voice.md`)
- Grille de cartes identiques, dégradé violet/bleu, halo lumineux, icônes décoratives, témoignages, chiffres inventés.
- Capture truquée ou illustration générée : uniquement des captures de l'application réelle.
- Tout bouton « Ouvrir l'application » tant qu'il n'existe pas de démo publique.

## Passe de critique avant de livrer
Une phrase de la page pourrait-elle décrire un autre produit ? Si oui, la réécrire avec un fait de Meridian.
