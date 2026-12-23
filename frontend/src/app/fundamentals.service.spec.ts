import { TestBed } from '@angular/core/testing';
import { FundamentalsService } from './fundamentals.service';

const KEY = 'meridian-fundamentals-details';

describe('FundamentalsService', () => {
  beforeEach(() => localStorage.clear());
  afterEach(() => vi.restoreAllMocks());

  it('starts folded', () => {
    expect(TestBed.inject(FundamentalsService).details()).toBe(false);
  });

  it('toggles and stores the choice', () => {
    const service = TestBed.inject(FundamentalsService);
    service.toggle();
    expect(service.details()).toBe(true);
    expect(localStorage.getItem(KEY)).toBe('open');
    service.toggle();
    expect(service.details()).toBe(false);
    expect(localStorage.getItem(KEY)).toBe('closed');
  });

  it('restores the stored choice', () => {
    localStorage.setItem(KEY, 'open');
    expect(TestBed.inject(FundamentalsService).details()).toBe(true);
  });

  it('ignores an invalid stored value', () => {
    localStorage.setItem(KEY, 'sideways');
    expect(TestBed.inject(FundamentalsService).details()).toBe(false);
  });

  it('still toggles when the storage is blocked', () => {
    const blocked = () => {
      throw new DOMException('blocked', 'SecurityError');
    };
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(blocked);
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(blocked);
    const service = TestBed.inject(FundamentalsService);
    expect(() => service.toggle()).not.toThrow();
    expect(service.details()).toBe(true);
  });
});
