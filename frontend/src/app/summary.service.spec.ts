import { signal } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import nflxSummary from '../testing/nflx-summary.json';
import { SummaryOut } from './api/types';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';
import { SummaryService } from './summary.service';

const SUMMARY = nflxSummary as SummaryOut;
const URL = '/api/assets/NFLX/summary';

describe('SummaryService', () => {
  let http: HttpTestingController;
  let service: SummaryService;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: MatrixService, useValue: { ticker: signal('NFLX'), asOf: signal(null) } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    service = TestBed.inject(SummaryService);
  });

  afterEach(() => {
    http.verify();
    localStorage.clear();
  });

  const ask = (from: string, to: string) => {
    service.show(from, to);
    return http.expectOne(`${URL}?from=${from}&to=${to}`);
  };

  it('starts idle and asks for the summary of the range of the selected ticker', () => {
    expect(service.state().kind).toBe('idle');
    service.show('2026-04-01', '2026-09-30');
    expect(service.state().kind).toBe('loading');
    http.expectOne(`${URL}?from=2026-04-01&to=2026-09-30`).flush(SUMMARY);
    expect(service.state().kind).toBe('ready');
    expect(service.summary()?.return).toBeCloseTo(-27.63, 2);
  });

  it('asks the open range again in the new language, and nothing once closed', () => {
    ask('2026-04-01', '2026-09-30').flush(SUMMARY);
    TestBed.inject(I18nService).set('en');
    TestBed.tick();
    const again = http.expectOne(`${URL}?from=2026-04-01&to=2026-09-30`);
    expect(again.request.headers.get('Accept-Language')).toBe('en');
    again.flush(SUMMARY);
    service.close();
    TestBed.inject(I18nService).set('fr');
    TestBed.tick();
    http.expectNone(() => true);
  });

  it('keeps only the answer to the latest request', () => {
    const slow = ask('2026-01-01', '2026-03-31');
    ask('2026-04-01', '2026-09-30').flush(SUMMARY);
    expect(slow.cancelled).toBe(true);
    expect(service.summary()?.from).toBe(SUMMARY.from);
    expect(service.state().kind).toBe('ready');
  });

  it('keeps the previous summary while loading', () => {
    ask('2026-04-01', '2026-09-30').flush(SUMMARY);
    const next = ask('2026-05-01', '2026-06-30');
    expect(service.state().kind).toBe('loading');
    expect(service.summary()).not.toBeNull();
    next.flush(SUMMARY);
  });

  it('turns an error into its detail and drops the previous summary', () => {
    ask('2026-04-01', '2026-09-30').flush(SUMMARY);
    const body = { detail: 'from is after to', code: 'range_reversed', params: {} };
    ask('2026-09-30', '2026-04-01').flush(body, { status: 422, statusText: 'x' });
    expect(service.state()).toEqual({ kind: 'error', ...body });
    expect(service.summary()).toBeNull();
  });

  it('goes back to idle and forgets the summary on close, and a late answer is cancelled', () => {
    ask('2026-04-01', '2026-09-30').flush(SUMMARY);
    const late = ask('2026-05-01', '2026-06-30');
    service.close();
    expect(late.cancelled).toBe(true);
    expect(service.state().kind).toBe('idle');
    expect(service.summary()).toBeNull();
  });
});
