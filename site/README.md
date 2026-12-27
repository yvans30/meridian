# Page de présentation

Page statique (HTML et CSS, sans script ni ressource externe), en français (`index.html`) et en anglais
(`en/index.html`). Spec : `docs/superpowers/specs/2026-12-26-presentation-site-design.md` ; diagramme :
`docs/diagrams/presentation-site.md`.

| Dossier | Contenu |
|---|---|
| `assets/site.css` | Feuille de style ; les tokens entre `tokens:*` sont des copies de `theme.css` et `brand-tokens.css` |
| `assets/fonts/` | Geist et Geist Mono (`woff2`, licence OFL) |
| `assets/logo/` | Lockups clair et sombre, favicon (copies de `docs/brand/logo/final/`) |
| `assets/img/` | 12 captures de l'application : `{grid,period,known}-{dark,light}-{fr,en}.webp` |
| `tools/capture.mjs` | Produit les captures |
| `tests/site.test.mjs` | Vérifie les pages |

## Commandes

```
node --test site/tests/site.test.mjs                 # vérifie la page
python3 -m http.server -d site 8090                  # la voir sur http://localhost:8090/
node site/tools/capture.mjs                          # refaire les captures
```

Les captures demandent l'application lancée (`http://localhost:4200/`, voir le `README.md` racine) et Brave ou Chrome
(`BROWSER_BIN` pour changer le chemin). Elles utilisent le ticker et la date « Connu au » définis en tête du script.

## À savoir

- Les lignes issues des cours (Performance, Marché) sont masquées sur les captures : les conditions de redistribution des
  cours de Massive n'ont pas été vérifiées et le dépôt est public. Les lever demande cette vérification.
- Pas de bouton « Ouvrir l'application » : il viendra avec une démo publique.
- Rien n'est publié : activer GitHub Pages (source : dossier `site/`) rendrait la page publique.
- Si la charte change, mettre à jour les tokens de `site.css` : le test échoue tant qu'ils diffèrent.

## Publication

`.github/workflows/pages.yml` teste puis publie `site/` sur GitHub Pages à chaque push qui le touche.
Réglage à faire une fois sur GitHub : Settings, Pages, Source : GitHub Actions.
