import { TestBed } from '@angular/core/testing';
import { OrderService } from './order.service';

describe('OrderService', () => {
  beforeEach(() => localStorage.clear());

  it('starts oldest first', () => {
    expect(TestBed.inject(OrderService).order()).toBe('oldest-first');
  });

  it('toggles and stores the choice', () => {
    const service = TestBed.inject(OrderService);
    service.toggle();
    expect(service.order()).toBe('newest-first');
    expect(localStorage.getItem('meridian-order')).toBe('newest-first');
    service.toggle();
    expect(service.order()).toBe('oldest-first');
  });

  it('restores the stored choice', () => {
    localStorage.setItem('meridian-order', 'newest-first');
    expect(TestBed.inject(OrderService).order()).toBe('newest-first');
  });

  it('ignores an invalid stored value', () => {
    localStorage.setItem('meridian-order', 'sideways');
    expect(TestBed.inject(OrderService).order()).toBe('oldest-first');
  });

  it('still toggles when the storage is blocked', () => {
    const blocked = () => {
      throw new DOMException('blocked', 'SecurityError');
    };
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(blocked);
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(blocked);
    const service = TestBed.inject(OrderService);
    expect(() => service.toggle()).not.toThrow();
    expect(service.order()).toBe('newest-first');
    vi.restoreAllMocks();
  });
});
