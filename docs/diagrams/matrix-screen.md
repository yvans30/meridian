# Écran de la matrice

```mermaid
flowchart LR
  subgraph Navigateur
    App --> Toolbar
    App --> Warnings
    App --> MatrixGrid
    Toolbar --> ThemeService
    Toolbar --> MatrixService
    MatrixGrid --> MatrixService
    MatrixGrid --> FundamentalsService["FundamentalsService (Détails, localStorage)"]
    MatrixGrid --> format["format.ts (fonctions pures)"]
  end
  MatrixService -- "/api/assets, /api/assets/{t}/matrix" --> Proxy["proxy ng serve"]
  Proxy -- "retire /api" --> API["FastAPI :8000"]
  OpenAPI["docs/api/openapi.json"] -. "npm run types" .-> Types["schema.d.ts"]
  Types -.-> MatrixService
```

`MatrixService` garde la dernière matrice reçue (grille grisée pendant un chargement) et ignore toute réponse plus
ancienne que la dernière demande. Le thème est un attribut `data-theme` sur la page ; `theme.css` définit les
variables de chaque thème.

Fondamentaux : `GET /assets/{t}/matrix` renvoie 22 lignes de plus pour une action qui en a, avec `marks` parallèle à
`values` (étiquette fiscale, date de dépôt, `is_new`). L'écran n'en calcule aucun chiffre : il replie les 15 lignes de
détail, met en gras la valeur nouvelle et en gris la valeur reportée.
