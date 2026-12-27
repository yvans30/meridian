# Banc des accueils A/B/C

Compare trois accueils de la page de présentation, à partir des mêmes captures et des mêmes textes.
Ouvrir `index.html` (ou `python3 -m http.server -d docs 8090`, puis `/site-bench/`).

- **A · Matrice** : l'accueil actuel, avec la bande de granularités qui s'anime.
- **B · Scènes** : trois gestes (lire, choisir, remonter), texte collant à gauche, une capture par scène.
- **C · Éditorial** : titre sur trois lignes, filet violet qui suit le défilement (le « méridien »).

Interrupteurs : ordinateur/mobile, animations/sans, rejouer. Les animations respectent `prefers-reduced-motion`.
Hors de `site/` exprès : le banc contient un script et ne doit pas être publié avec la page.
