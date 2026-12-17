import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Subject, catchError, map, of, startWith, switchMap } from 'rxjs';
import { AssetOut, MatrixOut } from './api/types';
import { Granularity } from './format';

export type State = { kind: 'loading' } | { kind: 'empty' } | { kind: 'error'; detail: string } | { kind: 'ready' };

@Injectable({ providedIn: 'root' })
export class MatrixService {
  private readonly http = inject(HttpClient);
  private readonly requests = new Subject<{ ticker: string; granularity: Granularity }>();

  readonly assets = signal<AssetOut[]>([]);
  readonly ticker = signal<string | null>(null);
  readonly granularity = signal<Granularity>('month');
  readonly state = signal<State>({ kind: 'loading' });
  // The last matrix received, still shown while the next one loads.
  readonly matrix = signal<MatrixOut | null>(null);

  constructor() {
    this.requests
      .pipe(
        // A newer request cancels the older one, so a slow answer can never replace a fresher one.
        switchMap(({ ticker, granularity }) =>
          this.http.get<MatrixOut>(`/api/assets/${ticker}/matrix`, { params: { granularity } }).pipe(
            map((matrix): [State, MatrixOut | null] => [{ kind: 'ready' }, matrix]),
            catchError((error) => of<[State, MatrixOut | null]>([failure(error), null])),
            startWith<[State, MatrixOut | null]>([{ kind: 'loading' }, null]),
          ),
        ),
      )
      .subscribe(([state, matrix]) => {
        this.state.set(state);
        if (matrix) this.matrix.set(matrix);
        else if (state.kind === 'error') this.matrix.set(null);
      });
    this.loadAssets();
  }

  selectTicker(ticker: string): void {
    this.ticker.set(ticker);
    this.load();
  }

  selectGranularity(granularity: Granularity): void {
    this.granularity.set(granularity);
    this.load();
  }

  private loadAssets(): void {
    this.state.set({ kind: 'loading' });
    this.http.get<AssetOut[]>('/api/assets').subscribe({
      next: (assets) => {
        this.assets.set(assets);
        if (assets.length === 0) return this.state.set({ kind: 'empty' });
        this.selectTicker(assets[0].ticker);
      },
      error: (error) => this.state.set(failure(error)),
    });
  }

  private load(): void {
    const ticker = this.ticker();
    if (ticker) this.requests.next({ ticker, granularity: this.granularity() });
    else if (this.state().kind === 'error') this.loadAssets();
  }
}

export function failure(error: unknown): State {
  const detail = error instanceof HttpErrorResponse ? error.error?.detail : undefined;
  if (typeof detail === 'string') return { kind: 'error', detail };
  const status = error instanceof HttpErrorResponse ? error.status : 0;
  return { kind: 'error', detail: `The API does not answer (HTTP ${status}). Is it running?` };
}
