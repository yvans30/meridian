# API de timeline

```mermaid
flowchart LR
  UI[Angular, sous-projet 4] -->|JSON| API[meridian.api]
  CLI[meridian.matrix] --> M[timeline.build_matrix]
  API --> M
  API --> S[timeline.build_summary]
  M --> Q["sql/matrix"]
  S --> R["sql/summary"]
  Q --> B[fonctions SQL communes]
  R --> B
  B --> DB[(PostgreSQL)]
```
