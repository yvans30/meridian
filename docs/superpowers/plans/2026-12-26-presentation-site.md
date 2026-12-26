# Plan : page de présentation (#26)

Spec : `docs/superpowers/specs/2026-12-26-presentation-site-design.md`. Un test d'abord, puis le code qui le fait passer.

- [x] **1. Test du site** (`site/tests/site.test.mjs`) : fichiers, aucune ressource externe, `alt`, liens internes, `hreflang`,
  vocabulaire interdit, tokens identiques à leur source. Il échoue (pas de page).
- [x] **2. Ressources** : polices Geist et Geist Mono et leurs licences, lockups et favicon, `site/assets/site.css` avec les
  tokens copiés entre marqueurs.
- [x] **3. Captures** : `site/tools/capture.mjs` (DevTools, Brave sans interface) produit les 12 images depuis l'application
  qui tourne ; lignes issues des cours masquées. Les regarder une à une.
- [x] **4. Pages** : `site/index.html` (FR) et `site/en/index.html` (EN), textes de la spec.
- [x] **5. Vérification** : test vert ; rendu sombre, clair, ordinateur, téléphone regardé.
- [x] **6. Documents** : `site/README.md`, `docs/STATUS.md`, `docs/DECISIONS.md` ; commit avec `Closes #26`.
