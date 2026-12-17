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
