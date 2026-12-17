# Matrix Screen Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** l'écran Angular qui affiche la matrice d'une action, en thème sombre ou clair (ticket #8).

**Architecture:** Angular (composants autonomes, signals) dans `frontend/`, proxy `/api` vers l'API Python, types générés
depuis `docs/api/openapi.json`, tableau à la main stylé par Tailwind v4.

**Tech Stack:** Angular (dernière version, 22 à ce jour), Tailwind v4, openapi-typescript, tests par défaut du CLI.

**Spec:** `docs/superpowers/specs/2026-12-17-matrix-screen-design.md`

## Global Constraints

- Travail sur `main`, sans branche. Commits sans mention d'IA, avec `Refs #8` en pied, `Closes #8` sur le dernier.
- Lignes de 120 colonnes remplies, commentaires rares. Code, commits et noms en anglais, libellés d'écran en français.
- Aucune requête vers un CDN : polices par paquets npm. Pas de CORS : tout passe par le proxy `/api`.
- Les composants ne lisent que des variables sémantiques de thème, jamais une couleur en dur.
- Tests depuis `frontend/` : `npm test`. API et base de développement lancées pour la preuve réelle (Task 7).

## Review Focus

- Semaine à cheval sur deux années : `2025-12-29` s'affiche `2026-W01`.
- Réponse lente d'une ancienne demande, arrivée après la plus récente : ignorée.
- Touches 1 à 5 avec le focus dans la liste des actions, ou avec Ctrl, ⌘ ou Alt : sans effet.
- Réponse d'erreur (404, 503, 500) : le `detail` s'affiche, la barre reste utilisable.
- Valeurs absentes partout dans une colonne : `—` sans « NaN » ni teinte.

---

### Task 1: Project scaffold

**Files:**
- Create: `frontend/` (Angular CLI : `ng new frontend --style=css --routing=false --skip-git`), `frontend/proxy.conf.json`
- Modify: `frontend/package.json`, `frontend/src/styles.css`, `README.md`

**Interfaces:**
- Produces: `npm start` (serveur de développement avec proxy), `npm test`, `npm run build`. `/api/x` est relayé vers
  `http://127.0.0.1:8000/x`. Tailwind v4 actif dans `styles.css`. Paquets `@fontsource-variable/geist` et
  `@fontsource/geist-mono` importés dans `styles.css`.

- [ ] **Step 1:** générer le projet avec le CLI (`npx @angular/cli@latest new ...`), sans le dépôt git imbriqué
- [ ] **Step 2:** ajouter Tailwind v4 selon le guide Angular de Tailwind, les polices, `proxy.conf.json`
  (`{"/api": {"target": "http://127.0.0.1:8000", "pathRewrite": {"^/api": ""}}}`) et le branchement dans `angular.json`
- [ ] **Step 3:** remplacer la page d'exemple par un `AppComponent` qui affiche « Meridian » avec une classe Tailwind
- [ ] **Step 4:** `npm test` et `npm run build`, attendus verts ; `npm start` sert la page
- [ ] **Step 5:** README : les deux commandes à lancer (API et écran). Commit `build: scaffold the Angular screen`

### Task 2: Types generated from the API contract

**Files:**
- Create: `frontend/src/app/api/schema.d.ts` (généré), `frontend/scripts/types-check.mjs`
- Modify: `frontend/package.json`

**Interfaces:**
- Produces: `npm run types` régénère `schema.d.ts` depuis `../docs/api/openapi.json` (openapi-typescript) ;
  `npm run types:check` échoue si la régénération diffère du fichier committé ; `npm test` lance `types:check` puis les
  tests ; `schema.d.ts` expose les types `MatrixOut`, `SummaryOut`, `AssetOut`.

- [ ] **Step 1:** écrire le script `types:check` et constater son échec tant que `schema.d.ts` n'existe pas
- [ ] **Step 2:** installer openapi-typescript, ajouter `types`, générer et committer `schema.d.ts`
- [ ] **Step 3:** modifier un type à la main, constater l'échec de `types:check`, puis annuler
- [ ] **Step 4:** `npm test`, attendu vert. Commit `build: generate the screen types from the API contract`

### Task 3: Pure formatting

**Files:**
- Create: `frontend/src/app/format.ts`, `frontend/src/app/format.spec.ts`

**Interfaces:**
- Produces:
  - `type Granularity = 'day' | 'week' | 'month' | 'quarter' | 'year'`
  - `formatValue(key: string, unit: string, value: number | null): string`
  - `unitLabel(unit: string): string` (`usd` → `$`, `percent` → `%`, `points` → `pts`, `shares` → `M`)
  - `periodLabel(granularity: Granularity, start: string): string`
  - `groupOf(key: string): 'PERFORMANCE' | 'MARCHÉ' | 'MACRO · US' | 'AUTRES'`
  - `intensity(granularity: Granularity, value: number | null): 'none' | 'low' | 'medium' | 'strong'`

- [ ] **Step 1: Write the failing tests**

```ts
it('shows signs on return and spread only, with a real minus', () => {
  expect(formatValue('return', 'percent', 20)).toBe('+20.00');
  expect(formatValue('return', 'percent', -3.8486)).toBe('−3.85');
  expect(formatValue('spread', 'points', -4.0436)).toBe('−4.0');
  expect(formatValue('us10y', 'percent', 4.02)).toBe('4.02');
  expect(formatValue('close', 'usd', 107.58)).toBe('107.58');
});
it('shows volume in millions and a missing value as a dash', () => {
  expect(formatValue('volume', 'shares', 1021014340)).toBe('1021.0');
  expect(formatValue('volume', 'shares', 12000)).toBe('0.0');
  expect(formatValue('return', 'percent', null)).toBe('—');
});
it('labels periods by granularity, with ISO weeks', () => {
  expect(periodLabel('month', '2026-03-01')).toBe('2026-03');
  expect(periodLabel('day', '2026-03-12')).toBe('2026-03-12');
  expect(periodLabel('quarter', '2026-04-01')).toBe('2026-Q2');
  expect(periodLabel('year', '2026-01-01')).toBe('2026');
  expect(periodLabel('week', '2026-03-09')).toBe('2026-W11');
  expect(periodLabel('week', '2025-12-29')).toBe('2026-W01');
  expect(periodLabel('week', '2024-12-30')).toBe('2025-W01');
});
it('groups rows and keeps unknown ones visible', () => {
  expect(groupOf('spread')).toBe('PERFORMANCE');
  expect(groupOf('volume')).toBe('MARCHÉ');
  expect(groupOf('inflation')).toBe('MACRO · US');
  expect(groupOf('something_new')).toBe('AUTRES');
});
it('grades the intensity of a return by absolute value, boundaries included', () => {
  expect(intensity('month', 4.99)).toBe('low');
  expect(intensity('month', -5)).toBe('medium');
  expect(intensity('month', 14.99)).toBe('medium');
  expect(intensity('month', 15)).toBe('strong');
  expect(intensity('day', 4)).toBe('strong');
  expect(intensity('year', 0)).toBe('low');
  expect(intensity('month', null)).toBe('none');
});
```

Thresholds (first, second) in percent: day 1.5 and 4, week 3 and 8, month 5 and 15, quarter 10 and 30, year 20 and 80.

- [ ] **Step 2: Run, expect FAIL** (module missing)
- [ ] **Step 3:** implement the five functions (ISO week with the Thursday rule, no date library)
- [ ] **Step 4: Run, expect PASS.** Commit `feat: format matrix values and period labels`

### Task 4: Themes and their contrast

**Files:**
- Create: `frontend/src/styles/theme.css`, `frontend/src/app/theme.service.ts`, `frontend/src/app/theme.service.spec.ts`,
  `frontend/src/app/theme-contrast.spec.ts`
- Modify: `frontend/src/styles.css`

**Interfaces:**
- Produces: `theme.css` with `[data-theme="dark"]` and `[data-theme="light"]` blocks of variables `--surface`, `--panel`,
  `--line`, `--ink`, `--muted`, `--up`, `--down`, `--warn-ink`, `--warn-bg`, `--heat-low-up`, `--heat-mid-up`,
  `--heat-strong-up`, `--heat-low-down`, `--heat-mid-down`, `--heat-strong-down`, `--on-strong`; mapped to Tailwind
  colour names in `@theme`. `ThemeService` : `theme: Signal<'dark' | 'light'>`, `toggle(): void`; sets `data-theme` on
  `document.documentElement`, stores the choice under the key `meridian-theme`, starts from `prefers-color-scheme` when
  nothing is stored.
- Dark values are those of the mockup (`#0A0C0F`, `#12151A`, `#232830`, `#E7E9EC`, `#8A93A1`, `#5AB0FF`, `#FF9F43`);
  light values are those of the spec, completed by the implementer to pass the contrast test.

- [ ] **Step 1: Write the failing tests**

```ts
it('starts from the system theme and remembers the choice', () => {
  localStorage.clear();
  mockSystemTheme('light');
  const service = TestBed.inject(ThemeService);
  expect(service.theme()).toBe('light');
  expect(document.documentElement.dataset['theme']).toBe('light');
  service.toggle();
  expect(document.documentElement.dataset['theme']).toBe('dark');
  expect(localStorage.getItem('meridian-theme')).toBe('dark');
});
it('prefers the stored choice to the system one', () => { /* stored 'dark', system 'light' -> dark */ });
it.each(['dark', 'light'])('keeps every text and background pair readable in the %s theme', (theme) => {
  for (const [text, background] of PAIRS) {
    expect(contrast(tokens(theme)[text], blendOnto(tokens(theme)[background]))).toBeGreaterThanOrEqual(4.5);
  }
});
```

`PAIRS` holds ink/surface, ink/panel, muted/surface, up/surface, down/surface, warn-ink/warn-bg, and `on-strong` over
each strong heat colour. Heat tints are semi-transparent: blend them over `--surface` before measuring.

- [ ] **Step 2: Run, expect FAIL**
- [ ] **Step 3:** write `theme.css`, `ThemeService`, and the contrast helpers (WCAG relative luminance)
- [ ] **Step 4: Run, expect PASS** (adjust the light values until it does). Commit `feat: add dark and light themes`

### Task 5: Matrix service and recorded fixture

**Files:**
- Create: `frontend/src/app/matrix.service.ts`, `frontend/src/app/matrix.service.spec.ts`,
  `frontend/src/testing/nflx-month.json`, `frontend/src/testing/assets.json`

**Interfaces:**
- Consumes: generated types (Task 2), `Granularity` (Task 3).
- Produces: `MatrixService` with signals `assets`, `ticker`, `granularity`, `state` where
  `state(): { kind: 'loading' | 'empty' } | { kind: 'error'; detail: string } | { kind: 'ready'; matrix: MatrixOut }`
  and the previous `matrix` stays readable while `kind` is `loading`; methods `selectTicker(t)`, `selectGranularity(g)`.
  Calls `GET /api/assets` once, then `GET /api/assets/{ticker}/matrix?granularity=` on each change. A response older than
  the last request is ignored.

- [ ] **Step 1:** record the fixtures from the running API on the development database, then commit them:
  `curl -s 'http://127.0.0.1:8000/assets/NFLX/matrix' > frontend/src/testing/nflx-month.json` and the same for `/assets`.
  Check by eye that the file holds 8 rows, 12 periods, a partial last period.
- [ ] **Step 2: Write the failing tests** (HttpTestingController)

```ts
it('loads the assets, selects the first one and asks for its monthly matrix', () => { /* GET /api/assets, then matrix?granularity=month */ });
it('ignores a slow answer that arrives after a newer request', () => {
  /* select 'week' then 'quarter'; flush quarter first, then week; state shows quarter */
});
it('keeps the previous matrix while loading and turns errors into their detail', () => {
  /* 404 {detail: 'no prices for X: run ...'} -> kind 'error', detail text */
});
it('reports an empty asset list', () => { /* GET /api/assets -> [] -> kind 'empty' */ });
```

- [ ] **Step 3: Run, expect FAIL.** **Step 4:** implement with `HttpClient`, `switchMap` or an equivalent latest-wins rule
- [ ] **Step 5: Run, expect PASS.** Commit `feat: load the matrix from the API`

### Task 6: Screen components

**Files:**
- Create: `frontend/src/app/{toolbar,matrix-grid,warnings}.component.ts` and their `.spec.ts`
- Modify: `frontend/src/app/app.component.ts` (and its template, spec)

**Interfaces:**
- Consumes: `MatrixService`, `ThemeService`, formatting functions.
- Produces: `AppComponent` composing a toolbar (asset list, `D W M Q Y` segmented control, theme button), a warnings
  banner (one line per message), the grid (a `<table>`: header cells with `periodLabel`, `*` and « partielle » on partial
  periods; group rows; data rows with label, `unitLabel`, `formatValue`; intensity classes on `return`, text colour on
  `spread`) and the states of the spec. Keys `1` to `5` select `day, week, month, quarter, year`.

- [ ] **Step 1: Write the failing tests** (the NFLX fixture, `HttpTestingController`)

```ts
it('renders 8 data rows under 3 groups and 12 period columns', () => { /* rows, headers count */ });
it('marks the partial period and shows the API warnings', () => { /* '*' on last header, banner text */ });
it('colours the return by intensity and the spread by sign', () => { /* classes on known cells */ });
it('shows a dash for a missing value and never NaN', () => { /* inflation null cell */ });
it('shows the detail of an API error and keeps the toolbar', () => { /* 404 */ });
it('tells how to add an asset when none is tracked', () => { /* contains "market add" */ });
it('changes granularity with the keys 1 to 5 but not from a select or with a modifier', () => { /* 3 keys cases */ });
it('toggles the theme with its button', () => { /* data-theme flips */ });
```

- [ ] **Step 2: Run, expect FAIL.** **Step 3:** implement the components with Tailwind classes on the semantic colours
- [ ] **Step 4: Run, expect PASS.** Commit `feat: show the matrix grid`

### Task 7: Real data proof and documents

**Files:**
- Create: `docs/diagrams/matrix-screen.md`
- Modify: `README.md`, `docs/{DECISIONS,ROADMAP,STATUS}.md`

- [ ] **Step 1:** start `python -m meridian.api` and `npm start`, open `http://localhost:4200`
- [ ] **Step 2:** compare with `python -m meridian.matrix NFLX` : same 12 months, same values to the displayed decimals,
  in each of the five granularities and in both themes. Take screenshots if the Chrome extension is connected,
  otherwise list what to look at and let the user confirm
- [ ] **Step 3:** write `D24` (grille à la main, Tailwind, thèmes) and `D25` (types générés), the diagram, the README
  section ; ROADMAP: sous-projet 4, livraison 1 faite, livraison 2 au ticket #10. `docs/STATUS.md` : keep the notes
  of the user
- [ ] **Step 4:** `npm test`, `npm run build`, backend `pytest` all green. Commit `docs: mark the matrix grid as delivered`
  with `Closes #8`
