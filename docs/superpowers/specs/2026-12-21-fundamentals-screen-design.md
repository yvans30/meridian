# Fondamentaux US, livraison 2 : API et écran

_2026-12-21 · statut : brouillon · ticket #13 · suite de `2026-12-20-fundamentals-design.md`_

## Intention

Voir les fondamentaux dans la grille, à côté du cours : pour chaque colonne, le dernier chiffre connu à la fin de cette
colonne, la valeur nouvelle (publiée dans la colonne) distinguée de la valeur reportée, avec sa période fiscale. Les
données et le SQL existent (livraison 1, commande `meridian.matrix`) ; cette livraison les expose dans l'API et les
affiche. L'écran ne calcule aucun chiffre financier.

## Objectifs

- L'API renvoie les 22 lignes de fondamentaux pour une action qui en a, avec leurs marques par cellule.
- L'écran les montre dans un groupe « FONDAMENTAUX » : 7 lignes visibles, le détail replié derrière un bouton.
- Une cellule dit si sa valeur est nouvelle ou reportée, de quelle période fiscale elle vient et depuis quand elle est
  publiée.

## Hors périmètre

Le panneau « Period detail » (rien sur les fondamentaux : à décider après avoir vu la grille), le téléphone (#11), le
français et l'anglais (#12), toute optimisation de vitesse (rien ne la justifie : l'écran demande 12 colonnes), un
avertissement pour une action sans fondamentaux (le groupe est simplement absent), les actions européennes.

## Approches retenues

| Décision | Retenu | Écarté | Raison |
|---|---|---|---|
| Lignes à l'écran | **7 visibles, 15 repliées** (« Détails ») | les 22 toujours visibles | 22 lignes repoussent la macro hors de l'écran |
| Montants | **nouvelle unité `usd_total`**, valeurs en dollars, l'écran affiche des millions | l'API divise par un million ; table des clés dans l'écran | l'unité fait partie du contrat, comme `shares` pour le volume |
| Marques | **champ `marks` parallèle à `values`**, ajouté sans rien casser | `values` devient une liste d'objets | contrat inchangé pour l'existant |

## Contrat de l'API

- `Unit` gagne `"usd_total"` : montant d'entreprise en dollars. Reçoivent cette unité `revenue`, `net_income`,
  `operating_income`, `operating_cash_flow`, `capex`, `free_cash_flow` et leurs variantes `_ttm`. `eps_diluted` et
  `eps_diluted_ttm` restent `usd` ; `_yoy` et `operating_margin_ttm` restent `percent`.
- `RowOut` gagne `marks: list[CellMarkOut | None]` (liste vide pour les 8 lignes existantes, sinon de même longueur que
  `values`). `CellMarkOut` = `{label: str | None, published_at: date, is_new: bool}`. `null` si la cellule est vide.
- `GET /assets/{ticker}/matrix` appelle `build_matrix(..., with_fundamentals=True)`. Une action sans fondamentaux, un
  ETF : les 8 lignes d'avant, aucune erreur. `GET /assets/{ticker}/summary` ne change pas.
- Les types TypeScript se régénèrent depuis l'OpenAPI (D25) ; `npm run types:check` doit passer.

```mermaid
flowchart LR
  DB[(observations)] --> F[fund_quarters, fund_ttm, fund_yoy]
  F --> L[22 fichiers SQL fund_*]
  L --> S[build_matrix, with_fundamentals]
  S --> A[GET /assets/ticker/matrix : values + marks]
  A --> G[MatrixGrid : groupe FONDAMENTAUX]
  T[FundamentalsService : Détails] --> G
```

## Écran

```
FONDAMENTAUX                                         [Détails ▸]
Dates de dépôt auprès de la SEC ; le communiqué précède en général de 1 à 3 jours.
                          2025-10     2025-11     2025-12     2026-01
Revenu M$                 11 510 ▌    11 510      11 510      12 051 ▌     ▌ et gras : valeur nouvelle
Résultat net M$            2 547 ▌     2 547       2 547       2 419 ▌     gris : valeur reportée
Résultat par action $       0.59 ▌      0.59        0.59        0.59       (T3 reporté : pas de T4 seul)
...
```

- **Groupe** : « FONDAMENTAUX », placé entre « MARCHÉ » et « MACRO · US ». Les 7 lignes visibles sont `revenue`,
  `net_income`, `eps_diluted`, `operating_income`, `operating_cash_flow`, `capex`, `free_cash_flow`.
- **Bouton « Détails »** dans l'en-tête du groupe (`aria-expanded`, `data-details-toggle`) : déplie les lignes `_yoy`,
  `_ttm` et `operating_margin_ttm`. Chaque ligne de détail s'affiche **sous son montant**, dans l'ordre de l'API
  (`revenue`, `revenue_yoy`, `revenue_ttm`, `net_income`…), la marge d'exploitation à la fin du groupe. L'état se garde
  dans `localStorage` (`meridian-fundamentals-details`), replié par défaut, comme `OrderService` (un
  `FundamentalsService`, lecture et écriture protégées contre un stockage bloqué).
- **Note** sous l'en-tête du groupe : « Dates de dépôt auprès de la SEC ; le communiqué de résultats précède en général
  de 1 à 3 jours. » Toujours affichée quand le groupe l'est.
- **Cellule nouvelle** (`is_new`) : chiffre en gras et trait vertical d'accent à gauche. Nouveau jeton de thème
  `--new-mark`, neutre (ni la couleur de sélection, ni celles de hausse ou de baisse, puisqu'un fait publié n'est ni
  l'un ni l'autre), défini dans les deux thèmes et testé dans `theme-contrast.spec.ts` (contraste d'un élément
  graphique, au moins 3 contre 1, sur le fond de la cellule). **Cellule reportée** (marque présente, `is_new` faux) :
  texte atténué (`text-muted`). **Sans marque** : inchangée.
- **Infobulle** de la cellule : `T4 2025 · publié le 2026-01-23 (il y a 36 jours)`, exemple pour la colonne de février
  2026. L'âge se compte de la publication à la fin de la colonne, ou à aujourd'hui pour une colonne en cours ; la date
  du jour vient de l'horloge du navigateur (pas de champ de plus dans le contrat), les tests figent l'horloge. Sans
  étiquette fiscale (`label` nul) : on omet la période.
- **Formats** : `usd_total` en millions, entier, séparateur de milliers (espace insécable fine) ; `usd` à 2 décimales
  (déjà le cas) ; `_yoy` signé (`+17.61`, `−3.20`) ; marge sans signe ; valeur absente `—`.
- **Sens des colonnes** : quand l'écran inverse l'ordre, `marks` s'inverse avec `values`.
- Pas de teinte de chaleur sur ces lignes. Libellés et définitions viennent de l'API (D27).

## Architecture

- Backend : `api/schemas.py` (`Unit`, `CellMarkOut`, `RowOut.marks`), `api/app.py` (la route n'appelle pas encore
  `build_matrix` avec `with_fundamentals=True` ; `CellMark` et `MatrixRow.marks` existent déjà côté domaine),
  `timeline/service.py` (unité `usd_total` pour les montants).
- Frontend : `format.ts` (groupe, unité, formats, `isDetail`), `fundamentals.service.ts` (nouveau), `matrix-grid.ts`
  (groupe, bouton, note, classes, infobulle, inversion des marques), types générés.

## Vérification

- API : une action avec faits renvoie les 22 lignes avec `marks` de même longueur que `values` ; un ETF et une action
  sans faits renvoient 8 lignes et des `marks` vides ; unités conformes ; contrat OpenAPI à jour.
- Écran, sur une réponse **réelle** enregistrée de NFLX (`/assets/NFLX/matrix`, mensuel) : groupe présent, 7 lignes
  repliées et 22 dépliées ; octobre 2025 : revenu 11 510 en gras avec trait ; novembre : gris ; janvier 2026 : 12 051 en
  gras ; BPA reporté en gris après le 10-K ; infobulle exacte ; état conservé après rechargement ; ordre inversé : le
  gras suit la bonne colonne ; contraste du texte atténué mesuré dans les deux thèmes.
- Preuve réelle : les valeurs de la grille via le proxy `localhost:4200/api` égalent `python -m meridian.matrix NFLX`.
  Le rendu dans un navigateur ne peut être vu que par l'utilisateur (l'extension du navigateur n'est pas connectée).

## À ne pas oublier

- La date de dépôt n'est pas celle du communiqué ; la note le dit, le chiffre n'est pas corrigé.
- Le groupe est absent pour un actif sans fondamentaux, sans message : si cela déroute, à revoir après avoir vu l'écran.
