import { Injectable, signal } from '@angular/core';

export type Order = 'oldest-first' | 'newest-first';
const STORAGE_KEY = 'meridian-order';

@Injectable({ providedIn: 'root' })
export class OrderService {
  readonly order = signal<Order>(this.initial());

  toggle(): void {
    const next = this.order() === 'oldest-first' ? 'newest-first' : 'oldest-first';
    this.order.set(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // storage blocked: the choice just won't survive a reload
    }
  }

  private initial(): Order {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored === 'newest-first' || stored === 'oldest-first') return stored;
    } catch {
      // storage blocked: use the default
    }
    return 'oldest-first';
  }
}
