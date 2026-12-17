# Period Detail Panel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** glisser sur l'en-tête de la grille sélectionne une plage de colonnes et ouvre un panneau avec le résumé de
l'API (ticket #10).

**Architecture:** deux services à signals (`SelectionService`, `SummaryService`), un composant `PeriodPanel`, et des
écouteurs de souris sur les en-têtes de `MatrixGrid`. Le résumé est demandé au relâchement, jamais pendant le glissé.

**Tech Stack:** Angular 22, Tailwind v4, Vitest (déjà en place dans `frontend/`).

**Spec:** `docs/superpowers/specs/2026-12-18-period-detail-design.md`

## Global Constraints

- Travail sur `main`, sans branche. Commits sans mention d'IA, `Refs #10` en pied, `Closes #10` sur le dernier.
- Lignes de 120 colonnes remplies, commentaires rares. Code et commits en anglais, libellés d'écran en français.
- Aucune couleur en dur dans les composants : variables de thème seulement (`frontend/src/styles/theme.css`).
- Pas de largeur fixe codée en dur pour le panneau (le téléphone viendra au ticket #11).
- Tests depuis `frontend/` : `npm test`. Le fichier `schema.d.ts` est généré : ne pas le modifier à la main.

## Review Focus

- Glissé de droite à gauche : `from` reste la plus ancienne colonne, `to` la plus récente.
- Bouton relâché hors de la grille ou de la fenêtre : le glissé se termine quand même, une seule fois.
- Réponse lente d'une plage plus ancienne arrivant après une plus récente : ignorée.
- Changement de granularité ou d'action avec le panneau ouvert : panneau fermé, plus de plage allumée.
- Erreur du résumé : le `detail` s'affiche, jamais le résumé d'une autre plage.
- Échap sans plage sélectionnée : sans effet ni requête ; texte de la page non sélectionné pendant le glissé.

---

### Task 1: Selection tint and range label

**Files:**
- Modify: `frontend/src/styles/theme.css`, `frontend/src/styles.css`, `frontend/src/app/theme-contrast.spec.ts`,
  `frontend/src/app/format.ts`, `frontend/src/app/format.spec.ts`

**Interfaces:**
- Produces: variable `--select-bg` (translucent, based on `--selection`) in both themes, Tailwind colour
  `select-bg`; `rangeLabel(granularity: Granularity, from: string, to: string): string` returning
  `${periodLabel(from)}` when equal, else `${periodLabel(from)} → ${periodLabel(to)}`.

- [ ] **Step 1: Write the failing tests.** In `format.spec.ts`:

```ts
it('labels a range with arrows, or one label for a single column', () => {
  expect(rangeLabel('month', '2026-04-01', '2026-09-01')).toBe('2026-04 → 2026-09');
  expect(rangeLabel('month', '2026-04-01', '2026-04-01')).toBe('2026-04');
  expect(rangeLabel('week', '2025-12-29', '2026-01-05')).toBe('2026-W01 → 2026-W02');
});
```

  In `theme-contrast.spec.ts`, add to `PAIRS`: `['ink', 'select-bg']`, `['up-ink', 'select-bg']`, `['down-ink', 'select-bg']`
  (the tint is blended over `--surface` by the existing helper).
- [ ] **Step 2: Run `npm test`, expect FAIL** (`rangeLabel` missing, `select-bg` undefined).
- [ ] **Step 3:** implement `rangeLabel` in `format.ts`; add `--select-bg` to both blocks of `theme.css` (alpha tint of
  each theme's `--selection`, tuned until the contrast test passes) and map it in `@theme inline`.
- [ ] **Step 4: Run `npm test`, expect PASS.** Commit `feat: add a selection tint and range labels`

### Task 2: Selection service

**Files:**
- Create: `frontend/src/app/selection.service.ts`, `frontend/src/app/selection.service.spec.ts`

**Interfaces:**
- Consumes: `MatrixService.ticker`, `MatrixService.granularity` (signals).
- Produces: `SelectionService` with `range: Signal<{ first: number; last: number } | null>` (indices, `first <= last`
  whatever the drag direction), `dragging: Signal<boolean>`, `begin(index: number): void`, `extend(index: number): void`,
  `end(): void`, `clear(): void`. `range()` returns `null` as soon as the ticker or the granularity differs from the one
  the selection was made under (store the pair with the range; no effect needed). `extend`/`end` without `begin` do
  nothing.

- [ ] **Step 1: Write the failing tests** (a `MatrixService` stubbed with two writable signals):

```ts
it('selects a single column on a click', () => { begin(3); end(); expect(range()).toEqual({ first: 3, last: 3 }); });
it('keeps first before last when dragging right to left', () => { begin(7); extend(2); end(); expect(range()).toEqual({ first: 2, last: 7 }); });
it('lights the range while dragging and reports it', () => { begin(1); extend(4); expect(dragging()).toBe(true); expect(range()).toEqual({ first: 1, last: 4 }); });
it('ignores extend and end without begin', () => { extend(3); end(); expect(range()).toBeNull(); expect(dragging()).toBe(false); });
it('ends the drag once even if end is called twice', () => { begin(1); end(); end(); expect(dragging()).toBe(false); });
it('forgets the range when the granularity or the ticker changes', () => {
  begin(1); end(); granularity.set('week'); expect(range()).toBeNull();
  granularity.set('month'); expect(range()).toBeNull();
});
it('clears on demand', () => { begin(1); end(); clear(); expect(range()).toBeNull(); });
```

- [ ] **Step 2: Run, expect FAIL.** **Step 3:** implement. **Step 4: Run, expect PASS.**
  Commit `feat: select a range of columns`

### Task 3: Summary service and recorded fixture

**Files:**
- Create: `frontend/src/app/summary.service.ts`, `frontend/src/app/summary.service.spec.ts`,
  `frontend/src/testing/nflx-summary.json`

**Interfaces:**
- Consumes: `SummaryOut` (generated types, add to `api/types.ts` if missing), `MatrixService.ticker`.
- Produces: `SummaryService` with `state: Signal<{ kind: 'idle' | 'loading' | 'ready' } | { kind: 'error'; detail: string }>`,
  `summary: Signal<SummaryOut | null>` (last good one, cleared on error and on `close()`), `show(from: string, to: string): void`
  (GET `/api/assets/{ticker}/summary` with params `from`, `to`), `close(): void`. Latest request wins (same `switchMap`
  rule and error text as `MatrixService`, whose `failure()` helper is exported and reused).

- [ ] **Step 1:** record the fixture with the API running on the development database:
  `curl -s 'http://127.0.0.1:8000/assets/NFLX/summary?from=2026-04-01&to=2026-09-30' | python3 -m json.tool > frontend/src/testing/nflx-summary.json`.
  Check by eye: return −27.63, benchmark 17.27 (rounded), spread −44.90, us10y 4.30 → 5.29, 4 macro rows.
- [ ] **Step 2: Write the failing tests** (HttpTestingController):

```ts
it('asks for the summary of the range of the selected ticker', () => { /* show(a, b) -> GET /api/assets/AAPL/summary?from=a&to=b */ });
it('keeps only the answer to the latest request', () => { /* show(a,b) then show(c,d); first is cancelled; summary is the second */ });
it('turns an error into its detail and drops the previous summary', () => { /* ready, then 422 {detail} -> error, summary() null */ });
it('goes back to idle and forgets the summary on close', () => { /* ready, close() -> idle, null; a late answer is cancelled */ });
it('keeps the previous summary while loading', () => { /* ready, show() -> loading, summary() still set */ });
```

- [ ] **Step 3: Run, expect FAIL.** **Step 4:** implement. **Step 5: Run, expect PASS.**
  Commit `feat: load the summary of a range`

### Task 4: Panel, selection in the grid, screen wiring

**Files:**
- Create: `frontend/src/app/period-panel.ts`
- Modify: `frontend/src/app/matrix-grid.ts`, `frontend/src/app/app.ts`, `frontend/src/app/app.spec.ts`

**Interfaces:**
- Consumes: `SelectionService`, `SummaryService`, `MatrixService.matrix`, `rangeLabel`, `formatValue`, `unitLabel`,
  `SummaryOut`, fixtures `nflx-month.json` and `nflx-summary.json`.
- Produces: header cells `th[data-period]` start a drag on `mousedown`, extend on `mouseenter`; a `mouseup` listener on
  `document` ends the drag (removed afterwards); on end, `SummaryService.show(periods[first].start, periods[last].end)`.
  Header and body cells of columns in the range carry `data-selected` and the class `bg-select-bg`; the grid sets
  `select-none` while dragging. `PeriodPanel` (`<aside data-panel>`) shows header (ticker, `rangeLabel`, « partielle »),
  performance block (`data-field="return" | "benchmark" | "spread"`), one `tr[data-macro]` per macro entry
  (`before → after`), the summary warnings in a `[data-warnings]` list, the states of the spec, and a ✕ button
  (`data-close`). `Escape` on `document` closes it only when a range exists. `App` lays out grid and panel side by side
  with responsive Tailwind classes (panel below the grid under the `lg` breakpoint is acceptable until ticket #11).
  Closing calls `SelectionService.clear()` and `SummaryService.close()`; a change of ticker or granularity closes the
  panel (watch `selection.range()` becoming `null` → `summary.close()`).

- [ ] **Step 1: Write the failing tests** in `app.spec.ts` (mouse events dispatched on the real headers):

```ts
it('lights the columns while dragging and asks nothing yet', () => { /* mousedown col 2, mouseenter col 5: 4 th and their cells data-selected; no summary request */ });
it('opens the panel on release with the NFLX figures', () => {
  /* drag col 3 -> col 8, mouseup on document: GET .../summary?from=<start col3>&to=<end col8>; flush fixture;
     panel shows −27.63, +17.27, −44.90, 4.30 → 5.29, and '2026-04 → 2026-09' */
});
it('sends the oldest column as from when dragging right to left', () => { /* mousedown col 8, enter col 3 */ });
it('selects one column on a simple click', () => { /* mousedown + mouseup on col 4 */ });
it('ends the drag when the button is released outside the grid', () => { /* mouseup on document.body */ });
it('replaces the selection on a new drag and ignores a slower answer', () => { /* two drags, flush second then first */ });
it('closes on escape and on the close button, and ignores escape without selection', () => { /* press Escape twice */ });
it('closes the panel when the granularity changes', () => { /* open, press 2, expect no panel and no data-selected */ });
it('shows the error detail and no old summary', () => { /* ready then a new drag answered 422 */ });
it('shows dashes for absent values and the summary warnings', () => { /* fixture variant: return null, warnings ['spy missing'] */ });
it('marks a partial range', () => { /* fixture variant partial: true -> "partielle" */ });
```

  Add `['ink', 'panel']`-style checks only if the panel introduces a new colour pair (the existing `PAIRS` already cover
  `ink`, `muted`, `up-ink`, `down-ink` on `panel`).
- [ ] **Step 2: Run `npm test`, expect FAIL.** **Step 3:** implement `PeriodPanel`, the grid listeners, the layout.
- [ ] **Step 4: Run `npm test` and `npm run build`, expect PASS.** Commit `feat: open the period detail panel`

### Task 5: Real data proof and documents

**Files:**
- Create: `docs/diagrams/period-detail.md`
- Modify: `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/STATUS.md`, `README.md` (if the launch text changes)

- [ ] **Step 1:** start `python -m meridian.api` and `npm start` (record the process ids, stop only those afterwards).
- [ ] **Step 2:** compare the panel inputs with `curl 'http://127.0.0.1:8000/assets/NFLX/summary?from=2026-04-01&to=2026-09-30'`
  through the proxy (`localhost:4200/api/...`): same JSON. Try a partial range (to the current month), a single column,
  and a range with no previous close at the start of the history. If the Chrome extension is connected, take screenshots
  in both themes; otherwise state that the render was not seen.
- [ ] **Step 3:** `D26` (sélection par glissé sur l'en-tête, résumé au relâchement, alternatives de la spec), diagram of
  `SelectionService` / `SummaryService` / `PeriodPanel`, ROADMAP (livraison 2 faite ; 3 = téléphone #11, langues #12),
  STATUS (prochaine action, dernière mise à jour).
- [ ] **Step 4:** `npm test`, `npm run build`, backend `pytest` all green. Commit `docs: mark the period detail as delivered`
  with `Closes #10`.
