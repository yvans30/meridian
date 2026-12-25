import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import assets from '../testing/assets.json';
import nflxMonth from '../testing/nflx-month.json';
import { AssetOut, MatrixOut } from './api/types';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';

const ASSETS = assets as AssetOut[];
const NFLX_MONTH = nflxMonth as MatrixOut;

describe('MatrixService', () => {
  let http: HttpTestingController;

  function start(): MatrixService {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
    return TestBed.inject(MatrixService);
  }

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  it('loads the assets, selects the first one and asks for its monthly matrix', () => {
    const service = start();
    expect(service.state().kind).toBe('loading');
    http.expectOne('/api/assets').flush(ASSETS);
    expect(service.ticker()).toBe('AAPL');
    http.expectOne('/api/assets/AAPL/matrix?granularity=month').flush(NFLX_MONTH);
    expect(service.state().kind).toBe('ready');
    expect(service.matrix()?.rows.length).toBe(8);
  });

  it('asks again when the ticker or the granularity changes', () => {
    const service = start();
    http.expectOne('/api/assets').flush(ASSETS);
    http.expectOne('/api/assets/AAPL/matrix?granularity=month').flush(NFLX_MONTH);
    service.selectTicker('NFLX');
    http.expectOne('/api/assets/NFLX/matrix?granularity=month').flush(NFLX_MONTH);
    service.selectGranularity('week');
    http.expectOne('/api/assets/NFLX/matrix?granularity=week').flush({ ...NFLX_MONTH, granularity: 'week' });
    expect(service.matrix()?.granularity).toBe('week');
  });

  it('keeps only the answer to the latest request', () => {
    const service = start();
    http.expectOne('/api/assets').flush(ASSETS);
    http.expectOne('/api/assets/AAPL/matrix?granularity=month').flush(NFLX_MONTH);
    service.selectGranularity('week');
    const slow = http.expectOne('/api/assets/AAPL/matrix?granularity=week');
    service.selectGranularity('quarter');
    http.expectOne('/api/assets/AAPL/matrix?granularity=quarter').flush({ ...NFLX_MONTH, granularity: 'quarter' });
    expect(slow.cancelled).toBe(true);
    expect(service.matrix()?.granularity).toBe('quarter');
    expect(service.state().kind).toBe('ready');
  });

  it('keeps the previous matrix while loading', () => {
    const service = start();
    http.expectOne('/api/assets').flush(ASSETS);
    http.expectOne('/api/assets/AAPL/matrix?granularity=month').flush(NFLX_MONTH);
    service.selectGranularity('day');
    expect(service.state().kind).toBe('loading');
    expect(service.matrix()?.granularity).toBe('month');
    http.expectOne('/api/assets/AAPL/matrix?granularity=day').flush(NFLX_MONTH);
  });

  it('turns an API error into its code, parameters and English sentence', () => {
    const service = start();
    http.expectOne('/api/assets').flush(ASSETS);
    const body = { detail: 'no prices for AAPL', code: 'asset_untracked', params: { ticker: 'AAPL' } };
    http.expectOne('/api/assets/AAPL/matrix?granularity=month').flush(body, { status: 404, statusText: 'x' });
    expect(service.state()).toEqual({ kind: 'error', ...body });
  });

  it('asks the matrix in the language of the screen, and again when it changes', () => {
    const service = start();
    http.expectOne('/api/assets').flush(ASSETS);
    const first = http.expectOne('/api/assets/AAPL/matrix?granularity=month');
    expect(first.request.headers.get('Accept-Language')).toBe(TestBed.inject(I18nService).lang());
    first.flush(NFLX_MONTH);
    TestBed.inject(I18nService).set('en');
    TestBed.tick();
    const again = http.expectOne('/api/assets/AAPL/matrix?granularity=month');
    expect(again.request.headers.get('Accept-Language')).toBe('en');
    again.flush(NFLX_MONTH);
    expect(service.state().kind).toBe('ready');
  });

  it('explains an answer that is not from the API', () => {
    const service = start();
    http.expectOne('/api/assets').flush('Bad Gateway', { status: 502, statusText: 'Bad Gateway' });
    expect(service.state()).toEqual({
      kind: 'error', code: 'api_unreachable', params: { status: '502' }, detail: 'The API does not answer (HTTP 502)',
    });
  });

  it('asks for the assets again when the first call failed', () => {
    const service = start();
    http.expectOne('/api/assets').flush('x', { status: 500, statusText: 'x' });
    service.selectGranularity('week');
    http.expectOne('/api/assets').flush(ASSETS);
    http.expectOne('/api/assets/AAPL/matrix?granularity=week').flush(NFLX_MONTH);
    expect(service.state().kind).toBe('ready');
  });

  it('reports an empty asset list', () => {
    const service = start();
    http.expectOne('/api/assets').flush([]);
    expect(service.state().kind).toBe('empty');
  });
});
