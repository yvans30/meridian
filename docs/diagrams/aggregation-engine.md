# Moteur d'agrégation

```mermaid
flowchart TD
  P[(prices)] --> A[adjusted_prices]
  C[(corporate_actions)] --> A
  O[(observations + vintages)] --> L[latest_values]
  P --> B[matrix_periods]
  A --> Q["sql/matrix : une requête par ligne"]
  L --> Q
  B --> Q
  Q --> S[timeline/service.build_matrix]
  S --> CLI[python -m meridian.matrix]
  S -.-> API[API, sous-projet 3]
```
