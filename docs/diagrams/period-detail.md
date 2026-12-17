# Panneau de détail de la période

```mermaid
flowchart LR
  Grid["MatrixGrid (en-têtes)"] -- "begin / extend / end" --> Sel["SelectionService"]
  Sel -- "range, dragging" --> Grid
  Sel -- "range" --> App
  Grid -- "mouseup : show(from, to)" --> Sum["SummaryService"]
  App -- "range = null : close()" --> Sum
  Sum -- "GET /api/assets/{t}/summary" --> API["FastAPI"]
  Sum -- "summary, state" --> Panel["PeriodPanel"]
  Sel -- "range" --> Panel
  Panel -- "closed" --> Sel
  Matrix["MatrixService"] -- "ticker, granularity" --> Sel
```

La plage est un couple d'indices de colonnes, rangés dans l'ordre quel que soit le sens du glissé. Elle est liée à
l'action et à la granularité sous lesquelles elle a été faite : dès que l'une change, elle disparaît et le panneau se
ferme. `SummaryService` annule la requête précédente à chaque nouvelle demande (la plus récente gagne).
