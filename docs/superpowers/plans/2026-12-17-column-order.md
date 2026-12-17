# Sens de lecture de la matrice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** un bouton qui bascule l'ordre des colonnes de la matrice (plus ancien à gauche par défaut), choix conservé.

**Architecture:** un `OrderService` (signal + `localStorage`, calqué sur `ThemeService`). `MatrixGrid` affiche une vue inversée des données de l'API ; `SelectionService` travaille sur les indices de cette vue ; le résumé demandé reste chronologique.

**Tech Stack:** Angular 22 (signaux, composants autonomes), Tailwind, tests `ng test`.

**Spec:** `docs/superpowers/specs/2026-12-17-column-order-design.md`.

## Global Constraints

- Aucun changement de l'API ni de la base ; l'API reste de la plus ancienne à la plus récente.
- Style : commentaires rares, lignes jusqu'à 120 colonnes. Code et noms en anglais, libellés d'interface en français.
- Tests depuis `frontend/` avec `npm test` ; `npm run types:check` ne doit pas échouer (aucun type généré ne change).
- Messages de commit courts, à l'impératif, **sans aucune mention d'IA ni trailer**.

## Review Focus

- `localStorage` bloqué : le bouton marche, sans erreur (tâche 1).
- Valeur stockée invalide : retour au sens par défaut (tâche 1).
- Glissé de droite à gauche en plus récent à gauche : mêmes `from`/`to` que dans l'autre sens (tâche 2).
- Changement de sens avec une sélection ouverte : sélection effacée, plus de panneau (tâche 2).
- La période partielle (`*`) reste sur sa colonne (tâche 2).

---

### Task 1: `OrderService`

**Files:**
- Create: `frontend/src/app/order.service.ts`, `frontend/src/app/order.service.spec.ts`

**Interfaces:**
- Produces: `type Order = 'oldest-first' | 'newest-first'` ; `OrderService` (`providedIn: 'root'`) avec
  `readonly order: WritableSignal<Order>` et `toggle(): void`. Clé de stockage : `meridian-order`.

- [ ] **Step 1: Write the failing tests** (même organisation que `theme.service.spec.ts`)
  - `it('starts oldest first')` : `order()` vaut `'oldest-first'` sans valeur stockée.
  - `it('toggles and stores the choice')` : après `toggle()`, `order()` vaut `'newest-first'` et
    `localStorage.getItem('meridian-order')` aussi ; un second `toggle()` revient à `'oldest-first'`.
  - `it('restores the stored choice')` : avec `'newest-first'` stocké, un nouveau service démarre ainsi.
  - `it('ignores an invalid stored value')` : avec `'sideways'`, `order()` vaut `'oldest-first'`.
  - `it('still toggles when the storage is blocked')` : `Storage.prototype.setItem` et `getItem` lèvent une erreur ;
    `toggle()` ne lève rien et `order()` change.
- [ ] **Step 2: Run** `npm test` (depuis `frontend/`). Expected: FAIL (fichier absent).
- [ ] **Step 3: Implement** `OrderService` avec le même `try/catch` que `ThemeService`.
- [ ] **Step 4: Run** `npm test`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: add the column order service"`

### Task 2: Vue inversée, sélection et résumé

**Files:**
- Modify: `frontend/src/app/matrix-grid.ts`, `frontend/src/app/selection.service.ts`
- Test: `frontend/src/app/selection.service.spec.ts`, `frontend/src/app/app.spec.ts`

**Interfaces:**
- Consumes: `OrderService.order` (tâche 1).
- Produces: `MatrixGrid.view: Signal<MatrixOut | null>` (`periods` et `rows[].values` inversés en
  `'newest-first'`, la donnée de `MatrixService` n'est pas modifiée) ; `SelectionService` inclut le sens dans son
  `context()` ; au relâchement, `SummaryService.show(from, to)` reçoit le plus petit `start` et le plus grand `end` des
  périodes de la plage affichée, comparés comme dates ISO et non par position.

- [ ] **Step 1: Write the failing tests**
  - `selection.service.spec.ts` : `it('drops the selection when the order changes')` : `begin(2)`, `end()`, puis
    `inject(OrderService).toggle()` et `TestBed.tick()` ; `range()` vaut `null`.
  - `app.spec.ts` (dans `describe('column order')`, avec la fixture `nflx-month.json`) :
    - `it('shows the oldest period on the left by default')` : le premier `[data-period]` porte le libellé de
      `periods[0]`.
    - `it('puts the newest period on the left once toggled, values following their columns')` : après un clic sur
      `[data-order-toggle]`, le premier `[data-period]` porte le libellé de la dernière période et la première cellule de la
      ligne `close` vaut la dernière valeur de l'API.
    - `it('asks for the same range whichever the order')` : glisser de la 3e à la 5e colonne en `oldest-first`, puis
      le même geste sur les mêmes périodes en `newest-first` (colonnes visuelles 8 à 10 sur 12) produit le même
      `GET .../summary` (`from` et `to` identiques).
    - `it('closes the panel and clears the selection when the order changes')`.
    - `it('keeps the partial mark on its own period')` : l'astérisque suit la période partielle après inversion.
- [ ] **Step 2: Run** `npm test`. Expected: FAIL.
- [ ] **Step 3: Implement** la vue calculée dans `MatrixGrid` (le gabarit lit `view()` à la place de
  `matrix.matrix()`), le sens dans `SelectionService.context()`, et le calcul `from`/`to` dans `release()`.
- [ ] **Step 4: Run** `npm test`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: show the matrix columns in either order"`

### Task 3: Bouton dans la barre d'outils

**Files:**
- Modify: `frontend/src/app/toolbar.ts`
- Test: `frontend/src/app/app.spec.ts`

**Interfaces:**
- Consumes: `OrderService`.
- Produces: un bouton `data-order-toggle`, libellé du sens courant (`Plus ancien à gauche` /
  `Plus récent à gauche`), `aria-pressed` vrai en `'newest-first'`, placé avant le bouton de thème.

- [ ] **Step 1: Write the failing test** : `it('labels the order toggle with the current direction')` : libellé initial
  `Plus ancien à gauche`, `aria-pressed="false"` ; après un clic, `Plus récent à gauche` et `aria-pressed="true"`.
- [ ] **Step 2: Run** `npm test`. Expected: FAIL.
- [ ] **Step 3: Implement** le bouton, mêmes classes Tailwind que le bouton de thème.
- [ ] **Step 4: Run** `npm test && npm run build`. Expected: PASS, build sans erreur.
- [ ] **Step 5: Documenter** : une décision D28 dans `docs/DECISIONS.md` (inversion côté écran, choix conservé),
  `docs/STATUS.md` mis à jour.
- [ ] **Step 6: Commit** `git commit -m "feat: add the column order toggle"`
