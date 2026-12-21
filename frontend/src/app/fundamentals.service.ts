import { Injectable, signal } from '@angular/core';

const STORAGE_KEY = 'meridian-fundamentals-details';

@Injectable({ providedIn: 'root' })
export class FundamentalsService {
  readonly details = signal(this.initial());

  toggle(): void {
    const next = !this.details();
    this.details.set(next);
    try {
      localStorage.setItem(STORAGE_KEY, next ? 'open' : 'closed');
    } catch {
      // storage blocked: the choice just won't survive a reload
    }
  }

  private initial(): boolean {
    try {
      return localStorage.getItem(STORAGE_KEY) === 'open';
    } catch {
      return false;
    }
  }
}
