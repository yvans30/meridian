import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import assets from '../testing/assets.json';
import nflxFundamentals from '../testing/nflx-fundamentals-month.json';
import nflxMonth from '../testing/nflx-month.json';
import nflxYear from '../testing/nflx-fundamentals-year.json';
import nflxSummary from '../testing/nflx-summary.json';
import nflxSummaryFundamentals from '../testing/nflx-summary-fundamentals.json';
import { AssetOut, MatrixOut, SummaryOut } from './api/types';
import { App } from './app';
import { FundamentalsService } from './fundamentals.service';
import { EN, FR } from './i18n';
import { OrderService } from './order.service';

const NFLX_MONTH = nflxMonth as MatrixOut;
const NFLX_FUNDAMENTALS = nflxFundamentals as MatrixOut;
const NFLX_YEAR = nflxYear as MatrixOut;
const SUMMARY = nflxSummary as SummaryOut;
const SUMMARY_FUNDAMENTALS = nflxSummaryFundamentals as SummaryOut;
const SUMMARY_APR_SEP = '/api/assets/AAPL/summary?from=2026-04-01&to=2026-09-30';
const MATRIX_URL = '/api/assets/AAPL/matrix?granularity=month';
const STALE = {
  code: 'series_stale' as const, params: { series: 'US_CPI_NSA', last: '2026-10-31' }, message: 'US_CPI_NSA stops',
};

describe('App', () => {
  let http: HttpTestingController;
  let fixture: ComponentFixture<App>;
  let screen: HTMLElement;

  async function open(matrix: MatrixOut | null = NFLX_MONTH) {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(App);
    screen = fixture.nativeElement;
    fixture.detectChanges();
    http.expectOne('/api/assets').flush(assets as AssetOut[]);
    if (matrix) http.expectOne(MATRIX_URL).flush(matrix);
    await fixture.whenStable();
    fixture.detectChanges();
  }

  const rows = () => [...screen.querySelectorAll<HTMLElement>('tbody tr[data-row]')];
  const cells = (key: string) => [...screen.querySelectorAll<HTMLElement>(`tr[data-row="${key}"] td`)];
  const press = (key: string, options: KeyboardEventInit = {}, target: EventTarget = document.body) => {
    target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, ...options }));
    fixture.detectChanges();
  };
  const withReturns = (values: (number | null)[]): MatrixOut => ({
    ...NFLX_MONTH,
    rows: NFLX_MONTH.rows.map((row) => (row.key === 'return' ? { ...row, values } : row)),
  });

  afterEach(() => http.verify());

  const header = (index: number) => screen.querySelectorAll<HTMLElement>('th[data-period]')[index];
  const mouse = (type: string, target: EventTarget, init: MouseEventInit = {}) => {
    const buttons = type === 'mouseenter' ? 1 : 0;
    target.dispatchEvent(new MouseEvent(type, { bubbles: true, buttons, ...init }));
    fixture.detectChanges();
  };
  const drag = (from: number, to: number, release: EventTarget = document) => {
    mouse('mousedown', header(from));
    if (to !== from) mouse('mouseenter', header(to));
    mouse('mouseup', release);
  };
  const panel = () => screen.querySelector<HTMLElement>('[data-panel]');
  const text = (selector: string) => panel()?.querySelector(selector)?.textContent?.replace(/\s+/g, ' ').trim();
  const field = (name: string) => text(`[data-field="${name}"]`);
  const macro = (key: string) => text(`tr[data-macro="${key}"]`);
  const selectedHeaders = () => screen.querySelectorAll('th[data-period][data-selected]').length;

  it('renders 8 data rows under 3 groups and 12 period columns', async () => {
    await open();
    expect(rows().length).toBe(8);
    expect([...screen.querySelectorAll('tr[data-group]')].map((g) => g.textContent?.trim())).toEqual([
      'PERFORMANCE', 'MARCHÉ', 'MACRO · US',
    ]);
    expect(screen.querySelectorAll('th[data-period]').length).toBe(12);
    expect(screen.querySelector('th[data-period]')?.textContent).toContain('2026-01');
    expect(rows()[0].textContent).toContain('Clôture ajustée');
    expect(cells('close')[11].textContent?.trim()).toBe('58,57');
  });

  it('marks the partial period and shows the API warnings', async () => {
    await open({ ...NFLX_MONTH, warnings: [STALE] });
    const last = [...screen.querySelectorAll('th[data-period]')].at(-1)!;
    expect(last.textContent).toContain('2026-12*');
    expect(last.textContent).toContain('partielle');
    expect(screen.querySelector('[data-warnings]')?.textContent).toContain(
      "US_CPI_NSA s'arrête au 2026-10-31 : lance python -m meridian.ingest US_CPI_NSA.");
  });

  it('shows no warning banner when there is no warning', async () => {
    await open();
    expect(screen.querySelector('[data-warnings]')).toBeNull();
  });

  it('colours the return by intensity and the spread by sign', async () => {
    await open(withReturns([20, -6, 1, -20, 0, null, 3, 3, 3, 3, 3, 3]));
    const heat = cells('return').map((cell) => cell.dataset['heat']);
    expect(heat.slice(0, 6)).toEqual(['strong-up', 'medium-down', 'low-up', 'strong-down', 'low-up', 'none']);
    const spread = cells('spread').map((cell) => cell.className);
    expect(spread[0]).toContain('text-down-ink');
    expect(spread[1]).toContain('text-up-ink');
  });

  it('shows a dash for a missing value and never NaN', async () => {
    await open();
    expect(cells('inflation')[11].textContent?.trim()).toBe('—');
    expect(screen.textContent).not.toContain('NaN');
  });

  it('keeps the previous grid, greyed, while a new one loads', async () => {
    await open();
    press('2');
    expect(screen.querySelector('table')?.getAttribute('aria-busy')).toBe('true');
    expect(rows().length).toBe(8);
    http.expectOne('/api/assets/AAPL/matrix?granularity=week').flush(NFLX_MONTH);
  });

  it('shows the detail of an API error and keeps the toolbar', async () => {
    await open(null);
    const body = { detail: 'no prices for AAPL', code: 'asset_untracked', params: { ticker: 'AAPL' } };
    http.expectOne(MATRIX_URL).flush(body, { status: 404, statusText: 'x' });
    fixture.detectChanges();
    expect(screen.querySelector('[role="alert"]')?.textContent).toContain(
      "AAPL n'a aucun cours : lance python -m meridian.market add AAPL.");
    expect(screen.querySelector('select')).not.toBeNull();
    expect(screen.querySelectorAll('[data-granularity]').length).toBe(5);
  });

  it('shows no grid nor warnings of an older matrix once a request fails', async () => {
    await open({ ...NFLX_MONTH, warnings: [STALE] });
    const select = screen.querySelector('select')!;
    select.value = 'SPY';
    select.dispatchEvent(new Event('change'));
    const failure = { status: 503, statusText: 'x' };
    http.expectOne('/api/assets/SPY/matrix?granularity=month').flush({ detail: 'boom' }, failure);
    fixture.detectChanges();
    expect(screen.querySelector('[role="alert"]')?.textContent).toContain('boom');
    expect(screen.querySelector('table')).toBeNull();
    expect(screen.querySelector('[data-warnings]')).toBeNull();
  });

  it('changes granularity from the physical digit keys of an AZERTY keyboard', async () => {
    await open();
    press('é', { code: 'Digit2' });
    http.expectOne('/api/assets/AAPL/matrix?granularity=week').flush(NFLX_MONTH);
    press('3', { code: 'Numpad3' });
    http.expectOne('/api/assets/AAPL/matrix?granularity=month').flush(NFLX_MONTH);
  });

  it('tells how to add an asset when none is tracked', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    http.expectOne('/api/assets').flush([]);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).toContain('market add');
  });

  it('changes granularity with the keys 1 to 5', async () => {
    await open();
    press('2');
    http.expectOne('/api/assets/AAPL/matrix?granularity=week').flush(NFLX_MONTH);
    press('5');
    http.expectOne('/api/assets/AAPL/matrix?granularity=year').flush(NFLX_MONTH);
    fixture.detectChanges();
    expect(screen.querySelector('[data-granularity="year"]')?.getAttribute('aria-pressed')).toBe('true');
  });

  it('ignores the keys from a field and with a modifier', async () => {
    await open();
    press('2', {}, screen.querySelector('select')!);
    press('2', { metaKey: true });
    press('2', { ctrlKey: true });
    press('2', { altKey: true });
    press('6');
    http.expectNone((request) => /granularity=(week|year)/.test(request.urlWithParams));
  });

  it('changes the asset from the list', async () => {
    await open();
    const select = screen.querySelector('select')!;
    select.value = 'SPY';
    select.dispatchEvent(new Event('change'));
    http.expectOne('/api/assets/SPY/matrix?granularity=month').flush(NFLX_MONTH);
  });

  describe('period detail', () => {
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };

    it('lights the columns while dragging and asks nothing yet', async () => {
      await open();
      mouse('mousedown', header(2));
      mouse('mouseenter', header(5));
      expect(selectedHeaders()).toBe(4);
      expect(screen.querySelectorAll('tr[data-row="close"] td[data-selected]').length).toBe(4);
      expect(panel()).toBeNull();
      mouse('mouseup', document);
      http.expectOne((request) => request.url.endsWith('/summary')).flush(SUMMARY);
    });

    it('opens the panel on release with the NFLX figures', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      await settle();
      expect(field('return')).toBe('−27,63 %');
      expect(field('benchmark')).toBe('+17,27 %');
      expect(field('spread')).toBe('−44,90 pts');
      expect(macro('us10y')).toContain('4,30 → 5,29');
      expect(panel()?.textContent).toContain('2026-04 → 2026-09');
      expect(selectedHeaders()).toBe(6);
    });

    it('sends the oldest column as from when dragging right to left', async () => {
      await open();
      drag(8, 3);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
    });

    it('selects one column on a simple click', async () => {
      await open();
      drag(4, 4);
      http.expectOne('/api/assets/AAPL/summary?from=2026-05-01&to=2026-05-31').flush(SUMMARY);
      expect(selectedHeaders()).toBe(1);
    });

    it('ends the drag when the button is released outside the grid', async () => {
      await open();
      drag(3, 8, document.body);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      mouse('mouseenter', header(10));
      expect(selectedHeaders()).toBe(6);
    });

    it('ignores a click on the old grid while the new one is loading', async () => {
      await open();
      press('5');
      mouse('mousedown', header(3));
      mouse('mouseup', document);
      http.expectOne('/api/assets/AAPL/matrix?granularity=year').flush({ ...NFLX_MONTH, granularity: 'year' });
      await settle();
      expect(selectedHeaders()).toBe(0);
      expect(panel()).toBeNull();
    });

    it('keeps the panel in place while a new range is dragged', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      await settle();
      mouse('mousedown', header(0));
      mouse('mouseenter', header(1));
      expect(panel()).not.toBeNull();
      mouse('mouseup', document);
      http.expectOne('/api/assets/AAPL/summary?from=2026-01-01&to=2026-02-28').flush(SUMMARY);
    });

    it('does not start a drag with the right button, and stops one whose release was lost', async () => {
      await open();
      mouse('mousedown', header(2), { button: 2, buttons: 2 });
      expect(selectedHeaders()).toBe(0);
      mouse('mousedown', header(2));
      mouse('mouseenter', header(3));
      mouse('mouseenter', header(6), { buttons: 0 });
      expect(selectedHeaders()).toBe(2);
      http.expectOne((request) => request.url.endsWith('/summary')).flush(SUMMARY);
    });

    it('replaces the selection on a new drag and ignores a slower answer', async () => {
      await open();
      drag(3, 8);
      const slow = http.expectOne(SUMMARY_APR_SEP);
      drag(0, 1);
      http.expectOne('/api/assets/AAPL/summary?from=2026-01-01&to=2026-02-28').flush({ ...SUMMARY, return: 1.5 });
      expect(slow.cancelled).toBe(true);
      await settle();
      expect(field('return')).toBe('+1,50 %');
      expect(selectedHeaders()).toBe(2);
    });

    it('closes on escape and on the close button, and ignores escape without selection', async () => {
      await open();
      press('Escape');
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      await settle();
      press('Escape');
      expect(panel()).toBeNull();
      expect(selectedHeaders()).toBe(0);
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      await settle();
      panel()!.querySelector<HTMLButtonElement>('[data-close]')!.click();
      fixture.detectChanges();
      expect(panel()).toBeNull();
    });

    it('closes the panel when the granularity changes', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      press('2');
      http.expectOne('/api/assets/AAPL/matrix?granularity=week').flush(NFLX_MONTH);
      await settle();
      expect(panel()).toBeNull();
      expect(selectedHeaders()).toBe(0);
    });

    it('shows the error detail and no old summary', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      drag(0, 1);
      http.expectOne('/api/assets/AAPL/summary?from=2026-01-01&to=2026-02-28').flush(
        {
          detail: 'no prices', code: 'no_prices_between',
          params: { ticker: 'AAPL', from: '2026-01-01', to: '2026-02-28' },
        },
        { status: 404, statusText: 'x' },
      );
      await settle();
      expect(panel()?.querySelector('[role="alert"]')?.textContent).toContain(
        'Aucun cours pour AAPL entre le 2026-01-01 et le 2026-02-28.');
      expect(field('return')).toBeUndefined();
    });

    it('shows dashes for absent values and the summary warnings', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush({
        ...SUMMARY,
        return: null,
        spread: null,
        warnings: [{ code: 'benchmark_untracked', params: { ticker: 'SPY' }, message: 'SPY is not tracked' }],
        macro: SUMMARY.macro.map((row) => ({ ...row, after: null })),
      });
      await settle();
      expect(field('return')).toBe('—');
      expect(field('spread')).toBe('—');
      expect(macro('us10y')).toContain('4,30 → —');
      expect(panel()?.querySelector('[data-warnings]')?.textContent).toContain(
        "SPY n'est pas suivi : lance market add SPY.");
      expect(panel()?.textContent).not.toContain('NaN');
    });

    it('marks a partial range', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush({ ...SUMMARY, partial: true });
      await settle();
      expect(panel()?.textContent).toContain('partielle');
    });
  });

  describe('column order', () => {
    const toggleOrder = () => {
      TestBed.inject(OrderService).toggle();
      fixture.detectChanges();
    };
    const closes = () => cells('close').map((cell) => cell.textContent?.trim());

    beforeEach(() => localStorage.clear());

    it('shows the oldest period on the left by default', async () => {
      await open();
      expect(header(0).textContent).toContain('2026-01');
      expect(header(11).textContent).toContain('2026-12');
    });

    it('puts the newest period on the left once toggled, values following their columns', async () => {
      await open();
      const before = closes();
      toggleOrder();
      expect(header(0).textContent).toContain('2026-12');
      expect(header(11).textContent).toContain('2026-01');
      expect(closes()).toEqual([...before].reverse());
    });

    it('labels the order toggle with the current direction', async () => {
      await open();
      const button = () => screen.querySelector<HTMLButtonElement>('[data-order-toggle]')!;
      expect(button().textContent?.trim()).toBe('Plus ancien à gauche');
      expect(button().getAttribute('aria-pressed')).toBe('false');
      button().click();
      fixture.detectChanges();
      expect(button().textContent?.trim()).toBe('Plus récent à gauche');
      expect(button().getAttribute('aria-pressed')).toBe('true');
      expect(header(0).textContent).toContain('2026-12');
    });

    it('keeps the partial mark on its own period', async () => {
      await open();
      toggleOrder();
      expect(header(0).textContent).toContain('2026-12*');
      expect(header(11).textContent).not.toContain('*');
    });

    it('asks for the same range whichever the order', async () => {
      await open();
      toggleOrder();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      await fixture.whenStable();
      drag(8, 3);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
    });

    it('titles the panel with the selected months when the newest is on the left', async () => {
      await open();
      toggleOrder();
      drag(0, 1);
      const { start } = NFLX_MONTH.periods[10];
      const { end } = NFLX_MONTH.periods[11];
      http.expectOne(`/api/assets/AAPL/summary?from=${start}&to=${end}`).flush(SUMMARY);
      await fixture.whenStable();
      fixture.detectChanges();
      expect(panel()?.textContent).toContain('2026-11 → 2026-12');
    });

    it('closes the panel and clears the selection when the order changes', async () => {
      await open();
      drag(3, 8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      await fixture.whenStable();
      fixture.detectChanges();
      expect(panel()).not.toBeNull();
      toggleOrder();
      await fixture.whenStable();
      fixture.detectChanges();
      expect(panel()).toBeNull();
      expect(selectedHeaders()).toBe(0);
    });
  });

  describe('fundamentals', () => {
    const toggle = () => screen.querySelector<HTMLButtonElement>('[data-details-toggle]')!;
    const groupNames = () =>
      [...screen.querySelectorAll('tr[data-group]')].map((g) => g.textContent?.replace(/\s+/g, ' ').trim());
    const keys = () => rows().map((row) => row.dataset['row']);
    const FUNDAMENTAL_KEYS = [
      'revenue', 'net_income', 'eps_diluted', 'operating_income', 'operating_cash_flow', 'capex', 'free_cash_flow',
    ];

    beforeEach(() => {
      localStorage.clear();
      vi.useFakeTimers({ toFake: ['Date'] });
      vi.setSystemTime(new Date('2026-12-21T12:00:00Z'));
    });
    afterEach(() => vi.useRealTimers());

    it('shows the group between the market and the macro, folded to 7 rows', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(groupNames().map((name) => name?.split(' Détails')[0])).toEqual([
        'PERFORMANCE', 'MARCHÉ', 'FONDAMENTAUX', 'MACRO · US',
      ]);
      expect(keys().filter((key) => FUNDAMENTAL_KEYS.includes(key!))).toEqual(FUNDAMENTAL_KEYS);
      expect(rows().length).toBe(15);
    });

    it('unfolds the details under their amount and keeps the margin last, and remembers it', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(toggle().getAttribute('aria-expanded')).toBe('false');
      toggle().click();
      fixture.detectChanges();
      expect(toggle().getAttribute('aria-expanded')).toBe('true');
      expect(rows().length).toBe(30);
      const shown = keys();
      expect(shown.slice(shown.indexOf('revenue'), shown.indexOf('revenue') + 3)).toEqual([
        'revenue', 'revenue_yoy', 'revenue_ttm',
      ]);
      expect(shown.indexOf('operating_margin_ttm')).toBe(shown.indexOf('free_cash_flow_ttm') + 1);
      expect(localStorage.getItem('meridian-fundamentals-details')).toBe('open');
      expect(TestBed.inject(FundamentalsService).details()).toBe(true);
    });

    it('opens unfolded when it was left unfolded', async () => {
      localStorage.setItem('meridian-fundamentals-details', 'open');
      await open(NFLX_FUNDAMENTALS);
      expect(rows().length).toBe(30);
    });

    it('says the dates are those of the SEC filings', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(screen.querySelector('[data-fundamentals-note]')?.textContent).toContain(
        'Dates de dépôt auprès de la SEC ; le communiqué de résultats précède en général de 1 à 3 jours.',
      );
    });

    it('marks a new value in bold and a carried one in grey', async () => {
      await open(NFLX_FUNDAMENTALS);
      const revenue = cells('revenue');
      expect(revenue[0].querySelector('[data-value]')?.textContent?.trim()).toBe('12\u202f051');
      expect(revenue[0].hasAttribute('data-new')).toBe(true);
      expect(revenue[0].classList).toContain('font-bold');
      expect(revenue[1].hasAttribute('data-carried')).toBe(true);
      expect(revenue[1].classList).toContain('text-muted');
      expect(revenue[1].classList).not.toContain('font-bold');
      expect(revenue[3].hasAttribute('data-new')).toBe(true);
      const eps = cells('eps_diluted');
      expect(eps[0].querySelector('[data-value]')?.textContent?.trim()).toBe('0,59');
      expect(eps[0].hasAttribute('data-carried')).toBe(true);
    });

    it('explains a carried cell on hover, counting to the end of its column', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(cells('revenue')[1].getAttribute('title')).toBe('T4 2025 · publié le 2026-01-23 (il y a 36 jours)');
    });

    it('counts to today for the column in progress', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(cells('revenue')[11].getAttribute('title')).toBe('T3 2026 · publié le 2026-10-21 (il y a 61 jours)');
    });

    it('takes today from the local calendar, not from UTC', async () => {
      vi.setSystemTime(new Date(2026, 11, 22, 0, 30));
      await open(NFLX_FUNDAMENTALS);
      expect(cells('revenue')[11].getAttribute('title')).toBe('T3 2026 · publié le 2026-10-21 (il y a 62 jours)');
    });

    it('leaves the period out when the fiscal label is missing', async () => {
      const rowsWithoutLabel = NFLX_FUNDAMENTALS.rows.map((row) =>
        row.key === 'revenue' ? { ...row, marks: row.marks.map((mark) => mark && { ...mark, label: null }) } : row,
      );
      await open({ ...NFLX_FUNDAMENTALS, rows: rowsWithoutLabel });
      expect(cells('revenue')[1].getAttribute('title')).toBe('publié le 2026-01-23 (il y a 36 jours)');
    });

    it('keeps the bold on the right column when the order is reversed', async () => {
      await open(NFLX_FUNDAMENTALS);
      TestBed.inject(OrderService).toggle();
      fixture.detectChanges();
      const revenue = cells('revenue');
      expect(revenue[11].hasAttribute('data-new')).toBe(true);
      expect(revenue[11].querySelector('[data-value]')?.textContent?.trim()).toBe('12\u202f051');
      expect(revenue[8].hasAttribute('data-new')).toBe(true);
      expect(revenue[10].hasAttribute('data-carried')).toBe(true);
      expect(revenue[0].hasAttribute('data-new')).toBe(false);
    });

    it('shows an empty cell as a dash, neither bold nor grey', async () => {
      const emptied = NFLX_FUNDAMENTALS.rows.map((row) =>
        row.key === 'capex'
          ? {
              ...row,
              values: row.values.map((v, i) => (i === 0 ? null : v)),
              marks: row.marks.map((m, i) => (i === 0 ? null : m)),
            }
          : row,
      );
      await open({ ...NFLX_FUNDAMENTALS, rows: emptied });
      const cell = cells('capex')[0];
      expect(cell.textContent?.trim()).toBe('—');
      expect(cell.hasAttribute('data-new') || cell.hasAttribute('data-carried')).toBe(false);
      expect(cell.getAttribute('title')).toBeNull();
    });

    it('still draws a grid from a response without marks, as an older API sends', async () => {
      const older = { ...NFLX_FUNDAMENTALS, rows: NFLX_FUNDAMENTALS.rows.map(({ marks, ...row }) => row) };
      await open(older as unknown as MatrixOut);
      expect(cells('revenue')[0].querySelector('[data-value]')?.textContent?.trim()).toBe('12\u202f051');
    });

    it('shows no group, button or note without fundamentals', async () => {
      await open();
      expect(groupNames().some((name) => name?.startsWith('FONDAMENTAUX'))).toBe(false);
      expect(toggle()).toBeNull();
      expect(screen.querySelector('[data-fundamentals-note]')).toBeNull();
    });
  });

  describe('touch and keyboard', () => {
    const SUMMARY_APR = '/api/assets/AAPL/summary?from=2026-04-01&to=2026-04-30';
    const tap = (index: number, moved = 0) => {
      const target = header(index);
      target.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'touch', clientX: 100 }));
      const release = { bubbles: true, pointerType: 'touch', clientX: 100 + moved };
      target.dispatchEvent(new PointerEvent('pointerup', release));
      fixture.detectChanges();
    };
    const enter = (index: number) => {
      header(index).dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
      fixture.detectChanges();
    };

    it('selects a range with a tap on its first column then one on its last', async () => {
      await open();
      tap(3);
      http.expectOne(SUMMARY_APR).flush(SUMMARY);
      expect(selectedHeaders()).toBe(1);
      tap(8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      expect(selectedHeaders()).toBe(6);
    });

    it('starts over on a third tap', async () => {
      await open();
      tap(3);
      http.expectOne(SUMMARY_APR).flush(SUMMARY);
      tap(8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      tap(3);
      http.expectOne(SUMMARY_APR).flush(SUMMARY);
      expect(selectedHeaders()).toBe(1);
    });

    it('takes a moving finger for a scroll, not a choice', async () => {
      await open();
      tap(3, 40);
      expect(selectedHeaders()).toBe(0);
    });

    it('lets the keyboard pick the same way, from focusable headers', async () => {
      await open();
      expect(header(3).getAttribute('tabindex')).toBe('0');
      enter(3);
      http.expectOne(SUMMARY_APR).flush(SUMMARY);
      enter(8);
      http.expectOne(SUMMARY_APR_SEP).flush(SUMMARY);
      expect(selectedHeaders()).toBe(6);
    });

    it('slides the panel up from the bottom on a narrow screen', async () => {
      await open();
      tap(3);
      http.expectOne(SUMMARY_APR).flush(SUMMARY);
      await fixture.whenStable();
      fixture.detectChanges();
      const host = screen.querySelector('app-period-panel')!;
      expect(host.classList).toContain('fixed');
      expect(host.classList).toContain('lg:static');
    });
  });

  describe('legibility', () => {
    const LEGEND = 'gras : publié dans la colonne · gris : dernier chiffre connu, repris d\'avant · — : aucune donnée';
    const legend = () => screen.querySelector('[data-legend]')?.textContent?.replace(/\s+/g, ' ').trim();

    beforeEach(() => localStorage.clear());

    it('explains bold and grey cells in a legend when some cell is marked', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(legend()).toBe(LEGEND);
    });

    it('shows no legend when no cell is marked', async () => {
      await open();
      expect(legend()).toBeUndefined();
    });

    it('draws a missing value fainter than a carried one', async () => {
      await open(withReturns([null, ...NFLX_MONTH.rows.find((row) => row.key === 'return')!.values.slice(1)]));
      expect(cells('return')[0].classList).toContain('text-faint');
    });

    it('keeps the dates on screen while the rows scroll', async () => {
      await open();
      expect([...screen.querySelectorAll('thead th')].every((th) => th.classList.contains('sticky'))).toBe(true);
    });

    it('indents the detail rows under their amount', async () => {
      localStorage.setItem('meridian-fundamentals-details', 'open');
      await open(NFLX_FUNDAMENTALS);
      const label = (key: string) => screen.querySelector(`tr[data-row="${key}"] th`)!;
      expect(label('revenue_ttm').classList).toContain('pl-8');
      expect(label('operating_margin_ttm').classList).toContain('pl-8');
      expect(label('revenue').classList).not.toContain('pl-8');
    });

    it('tells a screen reader whether a value is new or carried', async () => {
      await open(NFLX_FUNDAMENTALS);
      const hidden = (index: number) => cells('revenue')[index].querySelector('.sr-only')?.textContent?.trim();
      expect(hidden(0)).toBe('nouvelle valeur');
      expect(hidden(1)).toBe('valeur reportée');
      expect(cells('close')[0].querySelector('.sr-only')).toBeNull();
    });
  });

  describe('yearly view', () => {
    const keys = () => rows().map((row) => row.dataset['row']);
    const label = (key: string) => screen.querySelector(`tr[data-row="${key}"] th`)!;
    const covered = (key: string, index: number) =>
      cells(key)[index].querySelector('[data-coverage]')?.textContent?.trim();

    beforeEach(() => localStorage.clear());

    it('shows the twelve-month rows and folds the quarterly amounts', async () => {
      await open(NFLX_YEAR);
      expect(keys()).toContain('revenue_ttm');
      expect(keys()).toContain('operating_margin_ttm');
      expect(keys()).not.toContain('revenue');
      expect(keys().length).toBe(16);
    });

    it('says the yearly columns are not the fiscal year', async () => {
      await open(NFLX_YEAR);
      expect(screen.querySelector('[data-yearly-note]')?.textContent).toContain(
        "cumul des 4 derniers trimestres déposés à la fin de l'année affichée, pas l'exercice fiscal",
      );
    });

    it('writes the quarter each cell covers', async () => {
      await open(NFLX_YEAR);
      expect(covered('revenue_ttm', 1)).toBe('à fin T3 2025');
    });

    it('indents the quarterly amounts once unfolded', async () => {
      localStorage.setItem('meridian-fundamentals-details', 'open');
      await open(NFLX_YEAR);
      expect(label('revenue').classList).toContain('pl-8');
      expect(label('revenue_ttm').classList).not.toContain('pl-8');
    });

    it('writes no coverage and no yearly note in the monthly view', async () => {
      await open(NFLX_FUNDAMENTALS);
      expect(screen.querySelector('[data-coverage]')).toBeNull();
      expect(screen.querySelector('[data-yearly-note]')).toBeNull();
    });
  });

  describe('row labels', () => {
    const label = (key: string) => screen.querySelector<HTMLElement>(`tr[data-row="${key}"] th`)!;
    const words = (element: Element | null | undefined) => element?.textContent?.replace(/\s+/g, ' ').trim();

    it('shows each unit once in the grid', async () => {
      await open();
      expect(words(label('fed_funds'))).toBe('Taux Fed %');
      expect(words(label('spread'))).toBe('Écart au S&P 500 pts');
      expect(words(label('close'))).toBe('Clôture ajustée $');
    });

    it('describes each grid row on hover', async () => {
      await open();
      expect(label('spread').getAttribute('title')).toContain('SPY');
      expect(label('fed_funds').getAttribute('title')).toBe(
        NFLX_MONTH.rows.find((row) => row.key === 'fed_funds')!.description,
      );
    });

    it('shows each unit once in the panel and describes its rows', async () => {
      await open();
      mouse('mousedown', header(3));
      mouse('mouseenter', header(8));
      mouse('mouseup', document);
      http.expectOne(SUMMARY_APR_SEP).flush({
        ...SUMMARY,
        macro: SUMMARY.macro.map((row) => (row.key === 'unemployment' ? { ...row, before: null, after: null } : row)),
      });
      await fixture.whenStable();
      fixture.detectChanges();
      const row = (key: string) => panel()!.querySelector<HTMLElement>(`tr[data-macro="${key}"] th`)!;
      expect(words(row('fed_funds'))).toBe('Taux Fed %');
      const fedFunds = SUMMARY.macro.find((m) => m.key === 'fed_funds')!;
      expect(row('fed_funds').getAttribute('title')).toBe(fedFunds.description);
      expect(macro('unemployment')).toContain('— → —');
    });
  });

  it('toggles the theme with its button', async () => {
    localStorage.clear();
    await open();
    const before = document.documentElement.dataset['theme'];
    screen.querySelector<HTMLButtonElement>('[data-theme-toggle]')!.click();
    expect(document.documentElement.dataset['theme']).not.toBe(before);
  });

  describe('fundamentals of the range', () => {
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    const choose = async (summary: SummaryOut) => {
      await open(NFLX_FUNDAMENTALS);
      drag(0, 5);
      http.expectOne('/api/assets/AAPL/summary?from=2026-01-01&to=2026-06-30').flush(summary);
      await settle();
    };
    const filings = () => [...(panel()?.querySelectorAll<HTMLElement>('[data-filing]') ?? [])];
    const clean = (element: Element | null | undefined) => element?.textContent?.replace(/\s+/g, ' ').trim();

    it('shows the twelve-month figures known before the range and at its end', async () => {
      await choose(SUMMARY_FUNDAMENTALS);
      expect(text('tr[data-fundamental="revenue_ttm"]')).toContain('43 379 → 46 890');
      expect(text('tr[data-fundamental="operating_margin_ttm"]')).toContain('29,14 → 29,72');
    });

    it('lists the filings of the range with each quarter, its date and its change over a year', async () => {
      await choose(SUMMARY_FUNDAMENTALS);
      expect(filings().length).toBe(2);
      expect(clean(filings()[0].querySelector('[data-filing-title]'))).toBe('T4 2025 · publié le 2026-01-23');
      expect(clean(filings()[0].querySelector('[data-metric="revenue"]'))).toContain('12 051 (+17,61 %)');
      expect(clean(filings()[0].querySelector('[data-metric="eps_diluted"]'))).toContain('—');
      expect(clean(filings()[1].querySelector('[data-metric="eps_diluted"]'))).toContain('1,23 (+86,08 %)');
    });

    it('says when no filing fell in the range', async () => {
      await choose({ ...SUMMARY_FUNDAMENTALS, filings: [] });
      expect(panel()?.querySelector('[data-no-filing]')?.textContent).toContain('Aucun dépôt dans la plage.');
    });

    it('shows no fundamental block for an asset without fundamentals', async () => {
      await choose(SUMMARY);
      expect(panel()?.querySelector('[data-fundamentals-block]')).toBeNull();
      expect(field('return')).toBe('−27,63 %');
    });
  });

  describe('languages', () => {
    afterEach(() => localStorage.clear());

    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    // Every piece of a French sentence that English does not share, placeholders cut out.
    const frenchPieces = (Object.keys(FR) as (keyof typeof FR)[]).flatMap((key) =>
      FR[key].split(/\{\w+\}/).map((piece) => piece.trim())
        .filter((piece) => piece.length > 3 && !EN[key].includes(piece)),
    );
    const shownText = () => [
      screen.textContent ?? '',
      ...[...screen.querySelectorAll('[title], [aria-label]')].flatMap((element) => [
        element.getAttribute('title') ?? '', element.getAttribute('aria-label') ?? '',
      ]),
    ].join('\n');

    it('leaves no French text of the screen in English: grid, legend, notes, panel and warnings', async () => {
      localStorage.setItem('meridian-lang', 'en');
      // The API answers in English when asked: the French labels of the recorded answer are not the screen's.
      const english = NFLX_YEAR.rows.map((row) => ({ ...row, label: row.key, description: row.key }));
      await open({ ...NFLX_YEAR, granularity: 'month', rows: english, warnings: [STALE] });
      screen.querySelector<HTMLButtonElement>('[data-details-toggle]')!.click();
      fixture.detectChanges();
      mouse('mousedown', header(0));
      mouse('mouseup', document);
      const gaps = { code: 'benchmark_gaps' as const, params: { ticker: 'SPY' }, message: 'SPY lacks closes' };
      const keyed = <T extends { key: string }>(rows: T[]) =>
        rows.map((row) => ({ ...row, label: row.key, description: row.key }));
      http.expectOne((request) => request.url.endsWith('/summary')).flush({
        ...SUMMARY_FUNDAMENTALS, partial: true, warnings: [gaps], macro: keyed(SUMMARY_FUNDAMENTALS.macro),
        fundamentals: keyed(SUMMARY_FUNDAMENTALS.fundamentals),
        filings: SUMMARY_FUNDAMENTALS.filings.map((filing) => ({
          ...filing, label: filing.label?.replace('T', 'Q') ?? null, metrics: keyed(filing.metrics),
        })),
      });
      await settle();
      expect(screen.textContent).toContain('Metric');
      expect(screen.textContent).toContain('US_CPI_NSA stops at 2026-10-31: run python -m meridian.ingest US_CPI_NSA.');
      expect(frenchPieces.filter((piece) => shownText().includes(piece))).toEqual([]);
      expect(cells('close')[0].textContent?.trim()).toMatch(/^\d+\.\d\d$/);
    });

    it('writes the errors of the matrix and of the panel in English', async () => {
      localStorage.setItem('meridian-lang', 'en');
      await open(null);
      const body = { detail: 'no prices for AAPL', code: 'asset_untracked', params: { ticker: 'AAPL' } };
      http.expectOne(MATRIX_URL).flush(body, { status: 404, statusText: 'x' });
      fixture.detectChanges();
      expect(screen.querySelector('[role="alert"]')?.textContent).toContain(
        'No prices for AAPL: run python -m meridian.market add AAPL.');
      expect(frenchPieces.filter((piece) => shownText().includes(piece))).toEqual([]);
    });

    it('switches from French to English and asks the matrix again in English', async () => {
      await open();
      expect(screen.textContent).toContain('Métrique');
      screen.querySelector<HTMLButtonElement>('[data-lang-toggle]')!.click();
      await settle();
      const again = http.expectOne(MATRIX_URL);
      expect(again.request.headers.get('Accept-Language')).toBe('en');
      again.flush(NFLX_MONTH);
      await settle();
      expect(screen.textContent).toContain('Metric');
      expect(document.documentElement.lang).toBe('en');
    });
  });

  describe('brand', () => {
    it('shows the logo in the toolbar, drawn with the theme colours', async () => {
      await open();
      const logo = screen.querySelector('header svg[data-logo]');
      expect(logo?.querySelector('title')?.textContent).toBe('Meridian');
      expect(logo?.innerHTML).toContain('var(--selection)');
      expect(logo?.innerHTML).not.toMatch(/#[0-9a-f]{6}/i);
    });

    it('uses no 12 px text and gives the data rows the brand height', async () => {
      localStorage.setItem('meridian-fundamentals-details', 'open');
      await open({ ...NFLX_YEAR, granularity: 'month' });
      mouse('mousedown', header(0));
      mouse('mouseup', document);
      http.expectOne((request) => request.url.endsWith('/summary')).flush({ ...SUMMARY_FUNDAMENTALS, partial: true });
      await fixture.whenStable();
      fixture.detectChanges();
      expect(screen.querySelectorAll('.text-xs, [class*="text-[10px]"]').length).toBe(0);
      expect(screen.querySelector('tr[data-row="close"] th')?.className).toContain('h-(--row-h)');
      expect(screen.querySelector('tr[data-row="revenue_ttm"] th')?.className).toContain('h-(--row-h-compact)');
      localStorage.clear();
    });

    it('marks every warning with a sign, not with its colour alone', async () => {
      await open({ ...NFLX_MONTH, warnings: [STALE] });
      const item = screen.querySelector('[data-warnings] li');
      expect(item?.querySelector('[data-warn-marker]')?.textContent?.trim()).toBe('~');
    });
  });

  describe('known at a past date', () => {
    const pickDate = (value: string) => {
      const input = screen.querySelector<HTMLInputElement>('input[data-as-of]')!;
      input.value = value;
      input.dispatchEvent(new Event('change'));
      fixture.detectChanges();
    };

    it('asks the matrix and the range as known that day and says so in a banner', async () => {
      await open();
      expect(screen.querySelector('[data-as-of-banner]')).toBeNull();
      pickDate('2026-03-15');
      http.expectOne('/api/assets/AAPL/matrix?granularity=month&as_of=2026-03-15').flush(NFLX_MONTH);
      await fixture.whenStable();
      fixture.detectChanges();
      expect(screen.querySelector('[data-as-of-banner]')?.textContent).toContain(
        'Vue au 2026-03-15 : seul ce qui était publié ce jour-là apparaît');
      drag(0, 1);
      http.expectOne('/api/assets/AAPL/summary?from=2026-01-01&to=2026-02-28&as_of=2026-03-15').flush(SUMMARY);
    });

    it('goes back to today and forgets the range chosen in the past', async () => {
      await open();
      pickDate('2026-03-15');
      http.expectOne('/api/assets/AAPL/matrix?granularity=month&as_of=2026-03-15').flush(NFLX_MONTH);
      await fixture.whenStable();
      fixture.detectChanges();
      drag(0, 1);
      http.expectOne((request) => request.url.endsWith('/summary')).flush(SUMMARY);
      screen.querySelector<HTMLButtonElement>('[data-as-of-reset]')!.click();
      fixture.detectChanges();
      http.expectOne(MATRIX_URL).flush(NFLX_MONTH);
      await fixture.whenStable();
      fixture.detectChanges();
      expect(screen.querySelector('[data-as-of-banner]')).toBeNull();
      expect(screen.querySelector<HTMLInputElement>('input[data-as-of]')!.value).toBe('');
      expect(selectedHeaders()).toBe(0);
    });

    it('treats an emptied date as today', async () => {
      await open();
      pickDate('2026-03-15');
      http.expectOne('/api/assets/AAPL/matrix?granularity=month&as_of=2026-03-15').flush(NFLX_MONTH);
      pickDate('');
      http.expectOne(MATRIX_URL).flush(NFLX_MONTH);
    });
  });

  describe('tracking from the screen', () => {
    const ASSETS = assets as AssetOut[];
    const MSFT = { ...ASSETS[0], ticker: 'MSFT', name: 'Microsoft' };
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    const submit = (ticker: string) => {
      const input = screen.querySelector<HTMLInputElement>('input[data-track-input]')!;
      input.value = ticker;
      input.dispatchEvent(new Event('input'));
      screen.querySelector<HTMLFormElement>('form[data-track]')!.dispatchEvent(new Event('submit'));
      fixture.detectChanges();
    };

    afterEach(() => vi.useRealTimers());

    it('tracks a stock, shows it and follows its filings until they are loaded', async () => {
      await open();
      vi.useFakeTimers();
      submit(' msft ');
      const post = http.expectOne({ method: 'POST', url: '/api/assets' });
      expect(post.request.body).toEqual({ ticker: 'MSFT' });
      expect(screen.querySelector('[data-track-status]')?.textContent).toContain('Chargement des cours de MSFT…');
      post.flush({ asset: MSFT, fundamentals: 'pending' }, { status: 201, statusText: 'Created' });
      http.expectOne('/api/assets').flush([...ASSETS, MSFT]);
      http.expectOne('/api/assets/MSFT/matrix?granularity=month').flush(NFLX_MONTH);
      fixture.detectChanges();
      expect(screen.querySelector<HTMLSelectElement>('select')!.value).toBe('MSFT');
      expect(screen.querySelector('[data-track-status]')?.textContent).toContain(
        'Dépôts SEC de MSFT en cours de chargement…');
      await vi.advanceTimersByTimeAsync(3000);
      http.expectOne('/api/assets/MSFT/sync').flush({ fundamentals: 'pending' });
      await vi.advanceTimersByTimeAsync(3000);
      http.expectOne('/api/assets/MSFT/sync').flush({ fundamentals: 'done' });
      http.expectOne('/api/assets/MSFT/matrix?granularity=month').flush(NFLX_FUNDAMENTALS);
      fixture.detectChanges();
      expect(screen.querySelector('[data-track-status]')).toBeNull();
      expect(screen.querySelector<HTMLInputElement>('input[data-track-input]')!.value).toBe('');
    });

    it('stops asking after a while when the filings never end loading', async () => {
      await open();
      vi.useFakeTimers();
      submit('MSFT');
      http.expectOne({ method: 'POST', url: '/api/assets' }).flush({ asset: MSFT, fundamentals: 'pending' });
      http.expectOne('/api/assets').flush([...ASSETS, MSFT]);
      http.expectOne('/api/assets/MSFT/matrix?granularity=month').flush(NFLX_MONTH);
      for (let i = 0; i < 100; i++) {
        await vi.advanceTimersByTimeAsync(3000);
        http.match('/api/assets/MSFT/sync').forEach((request) => request.flush({ fundamentals: 'pending' }));
      }
      await vi.advanceTimersByTimeAsync(30000);
      expect(http.match('/api/assets/MSFT/sync')).toEqual([]);
      fixture.detectChanges();
      expect(screen.querySelector('[data-track-status]')?.textContent).toContain(
        "Les dépôts SEC de MSFT n'ont pas pu être chargés");
    });

    it('says why a ticker is refused, in the language of the screen', async () => {
      await open();
      submit('NOPE');
      http.expectOne({ method: 'POST', url: '/api/assets' }).flush(
        { detail: 'unknown ticker NOPE', code: 'unknown_ticker', params: { ticker: 'NOPE' } },
        { status: 404, statusText: 'x' });
      fixture.detectChanges();
      expect(screen.querySelector('[data-track-error]')?.textContent).toContain(
        'NOPE : ticker inconnu de la source de cours.');
    });

    it('untracks the shown stock after a second click and shows the next one', async () => {
      await open();
      const button = () => screen.querySelector<HTMLButtonElement>('button[data-untrack]')!;
      button().click();
      fixture.detectChanges();
      expect(button().textContent).toContain('Confirmer le retrait de AAPL');
      button().click();
      fixture.detectChanges();
      http.expectOne({ method: 'DELETE', url: '/api/assets/AAPL' }).flush(null, { status: 204, statusText: 'x' });
      http.expectOne('/api/assets').flush(ASSETS.slice(1));
      http.expectOne('/api/assets/NFLX/matrix?granularity=month').flush(NFLX_MONTH);
      await settle();
      expect(screen.querySelector<HTMLSelectElement>('select')!.value).toBe('NFLX');
    });

    it('offers no untracking for the market benchmark', async () => {
      await open();
      const select = screen.querySelector('select')!;
      select.value = 'SPY';
      select.dispatchEvent(new Event('change'));
      http.expectOne('/api/assets/SPY/matrix?granularity=month').flush(NFLX_MONTH);
      await settle();
      expect(screen.querySelector('button[data-untrack]')).toBeNull();
    });
  });
});
