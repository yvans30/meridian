import { TestBed } from '@angular/core/testing';
import { ThemeService } from './theme.service';

function mockSystemTheme(theme: 'dark' | 'light') {
  window.matchMedia = ((query: string) => ({ matches: query.includes('light') && theme === 'light' })) as never;
}

describe('ThemeService', () => {
  beforeEach(() => {
    localStorage.clear();
    delete document.documentElement.dataset['theme'];
  });

  it('starts from the system theme and remembers the choice', () => {
    mockSystemTheme('light');
    const service = TestBed.inject(ThemeService);
    expect(service.theme()).toBe('light');
    expect(document.documentElement.dataset['theme']).toBe('light');
    service.toggle();
    expect(service.theme()).toBe('dark');
    expect(document.documentElement.dataset['theme']).toBe('dark');
    expect(localStorage.getItem('meridian-theme')).toBe('dark');
  });

  it('prefers the stored choice to the system one', () => {
    mockSystemTheme('light');
    localStorage.setItem('meridian-theme', 'dark');
    expect(TestBed.inject(ThemeService).theme()).toBe('dark');
  });

  it('works when the browser storage is blocked', () => {
    mockSystemTheme('light');
    const blocked = () => {
      throw new DOMException('blocked', 'SecurityError');
    };
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(blocked);
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(blocked);
    const service = TestBed.inject(ThemeService);
    expect(service.theme()).toBe('light');
    service.toggle();
    expect(document.documentElement.dataset['theme']).toBe('dark');
    vi.restoreAllMocks();
  });

  it('falls back to dark when the browser cannot tell', () => {
    (window as { matchMedia?: unknown }).matchMedia = undefined;
    expect(TestBed.inject(ThemeService).theme()).toBe('dark');
  });
});
