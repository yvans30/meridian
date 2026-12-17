import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import assets from '../testing/assets.json';
import nflxMonth from '../testing/nflx-month.json';
import { AssetOut, MatrixOut } from './api/types';
import { App } from './app';

const NFLX_MONTH = nflxMonth as MatrixOut;
const MATRIX_URL = '/api/assets/AAPL/matrix?granularity=month';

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

  it('renders 8 data rows under 3 groups and 12 period columns', async () => {
    await open();
    expect(rows().length).toBe(8);
    expect([...screen.querySelectorAll('tr[data-group]')].map((g) => g.textContent?.trim())).toEqual([
      'PERFORMANCE', 'MARCHÉ', 'MACRO · US',
    ]);
    expect(screen.querySelectorAll('th[data-period]').length).toBe(12);
    expect(screen.querySelector('th[data-period]')?.textContent).toContain('2026-01');
    expect(rows()[0].textContent).toContain('Clôture ajustée');
    expect(cells('close')[11].textContent?.trim()).toBe('58.57');
  });

  it('marks the partial period and shows the API warnings', async () => {
    await open({ ...NFLX_MONTH, warnings: ['inflation stops at 2026-10'] });
    const last = [...screen.querySelectorAll('th[data-period]')].at(-1)!;
    expect(last.textContent).toContain('2026-12*');
    expect(last.textContent).toContain('partielle');
    expect(screen.querySelector('[data-warnings]')?.textContent).toContain('inflation stops at 2026-10');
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
    const detail = 'no prices for AAPL: run market add';
    http.expectOne(MATRIX_URL).flush({ detail }, { status: 404, statusText: 'x' });
    fixture.detectChanges();
    expect(screen.querySelector('[role="alert"]')?.textContent).toContain('no prices for AAPL: run market add');
    expect(screen.querySelector('select')).not.toBeNull();
    expect(screen.querySelectorAll('[data-granularity]').length).toBe(5);
  });

  it('shows no grid nor warnings of an older matrix once a request fails', async () => {
    await open({ ...NFLX_MONTH, warnings: ['old warning'] });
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

  it('toggles the theme with its button', async () => {
    localStorage.clear();
    await open();
    const before = document.documentElement.dataset['theme'];
    screen.querySelector<HTMLButtonElement>('[data-theme-toggle]')!.click();
    expect(document.documentElement.dataset['theme']).not.toBe(before);
  });
});
