import { TestBed } from '@angular/core/testing';
import { EN, FR } from './i18n';
import { I18nService } from './i18n.service';

const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map((found) => found[1]).sort();

describe('dictionaries', () => {
  it('have the same keys and the same placeholders in French and English', () => {
    expect(Object.keys(EN).sort()).toEqual(Object.keys(FR).sort());
    for (const key of Object.keys(FR) as (keyof typeof FR)[]) {
      expect(placeholders(EN[key])).toEqual(placeholders(FR[key]));
    }
  });
});

describe('I18nService', () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  const service = () => TestBed.inject(I18nService);

  it('starts in French, or in the language kept from the last visit', () => {
    expect(service().lang()).toBe('fr');
    TestBed.resetTestingModule();
    localStorage.setItem('meridian-lang', 'en');
    expect(service().lang()).toBe('en');
  });

  it('switches language, keeps it and fills the placeholders', () => {
    service().toggle();
    expect(service().lang()).toBe('en');
    expect(localStorage.getItem('meridian-lang')).toBe('en');
    expect(service().t('error.api_unreachable', { status: '502' })).toBe(
      'The API does not answer (HTTP 502). Is it running?');
    expect(document.documentElement.lang).toBe('en');
  });

  it('still switches when the storage is blocked', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('blocked'); });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('blocked'); });
    const before = service().lang();
    service().toggle();
    expect(service().lang()).not.toBe(before);
  });

  it('translates a code from the API, or falls back to its English sentence', () => {
    expect(service().notice('warning', { code: 'series_stale', params: { series: 'US10Y', last: '2025-11-28' } }))
      .toBe('US10Y s\'arrête au 2025-11-28 : lance python -m meridian.ingest US10Y.');
    expect(service().notice('error', { code: 'unheard_of', params: {}, detail: 'something broke' }))
      .toBe('something broke');
  });
});
