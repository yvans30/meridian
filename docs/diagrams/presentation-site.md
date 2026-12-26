# Page de présentation

```mermaid
flowchart LR
  App["Application locale (Angular, API)"] -- "capture.mjs : DevTools, 3 états × 2 thèmes × 2 langues" --> Img["site/assets/img/*.webp"]
  Brand["docs/brand : tokens, logo"] -- "copie vérifiée par test" --> Css["site/assets/site.css, logo/"]
  Fonts["Geist, Geist Mono (woff2, licence OFL)"] --> Css
  Img --> FR["site/index.html (FR)"]
  Img --> EN["site/en/index.html (EN)"]
  Css --> FR
  Css --> EN
  FR -- "hreflang" --- EN
  FR -- "lien" --> Repo["github.com/yvans30/meridian"]
```

Les images sont produites par `site/tools/capture.mjs` à partir de l'application qui tourne ; les tokens et le logo sont
des copies que `site/tests/site.test.mjs` compare à leur source.
