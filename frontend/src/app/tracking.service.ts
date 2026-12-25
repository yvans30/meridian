import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Subscription, switchMap, take, takeWhile, timer } from 'rxjs';
import { Failure, MatrixService, failure } from './matrix.service';

type Sync = { fundamentals: 'pending' | 'done' | 'failed' | 'none' | null };
export type TrackState =
  | { kind: 'idle' }
  | { kind: 'adding' | 'filings' | 'filings-failed'; ticker: string }
  | Failure;

const POLL_MS = 3000;
// Five minutes: past that the load is lost (API restarted) and the nightly refresh takes over.
const MAX_POLLS = 100;

@Injectable({ providedIn: 'root' })
export class TrackingService {
  private readonly http = inject(HttpClient);
  private readonly matrix = inject(MatrixService);
  private polling?: Subscription;

  readonly state = signal<TrackState>({ kind: 'idle' });

  track(input: string): void {
    const ticker = input.trim().toUpperCase();
    if (!ticker) return;
    this.polling?.unsubscribe();
    this.state.set({ kind: 'adding', ticker });
    this.http.post<{ fundamentals: Sync['fundamentals'] }>('/api/assets', { ticker }).subscribe({
      next: ({ fundamentals }) => {
        this.matrix.reloadAssets(ticker);
        if (fundamentals === 'pending') this.follow(ticker);
        else this.state.set({ kind: 'idle' });
      },
      error: (error) => this.state.set(failure(error)),
    });
  }

  untrack(ticker: string): void {
    this.http.delete(`/api/assets/${ticker}`).subscribe({
      next: () => this.matrix.reloadAssets(),
      error: (error) => this.state.set(failure(error)),
    });
  }

  dismiss(): void {
    this.state.set({ kind: 'idle' });
  }

  // The filings load after the answer: ask until they are there, then show them.
  private follow(ticker: string): void {
    this.state.set({ kind: 'filings', ticker });
    let asked = 0;
    this.polling = timer(POLL_MS, POLL_MS)
      .pipe(
        switchMap(() => this.http.get<Sync>(`/api/assets/${ticker}/sync`)),
        takeWhile((sync) => sync.fundamentals === 'pending', true),
        take(MAX_POLLS),
      )
      .subscribe({
        next: (sync) => {
          if (sync.fundamentals === 'pending') return void (++asked === MAX_POLLS && this.lost(ticker));
          if (sync.fundamentals === 'failed') return this.lost(ticker);
          this.state.set({ kind: 'idle' });
          if (this.matrix.ticker() === ticker) this.matrix.reload();
        },
        error: () => this.lost(ticker),
      });
  }

  private lost(ticker: string): void {
    this.state.set({ kind: 'filings-failed', ticker });
  }
}
