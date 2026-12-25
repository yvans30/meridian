import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, effect, inject, signal, untracked } from '@angular/core';
import { Subject, catchError, map, of, startWith, switchMap } from 'rxjs';
import { AssetOut, MatrixOut } from './api/types';
import { Granularity } from './format';
import { I18nService } from './i18n.service';

type Request = { ticker: string; granularity: Granularity; lang: string; asOf: string | null };
export type Failure = { kind: 'error'; code: string; params: Record<string, string>; detail: string };
export type State = { kind: 'loading' } | { kind: 'empty' } | Failure | { kind: 'ready' };

@Injectable({ providedIn: 'root' })
export class MatrixService {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(I18nService);
  private readonly requests = new Subject<Request>();

  readonly assets = signal<AssetOut[]>([]);
  readonly ticker = signal<string | null>(null);
  readonly granularity = signal<Granularity>('month');
  // A past day the screen is read at: nothing published after it shows. Null is today.
  readonly asOf = signal<string | null>(null);
  readonly state = signal<State>({ kind: 'loading' });
  // The last matrix received, still shown while the next one loads.
  readonly matrix = signal<MatrixOut | null>(null);

  constructor() {
    this.requests
      .pipe(
        // A newer request cancels the older one, so a slow answer can never replace a fresher one.
        switchMap(({ ticker, granularity, lang, asOf }) =>
          this.http.get<MatrixOut>(`/api/assets/${ticker}/matrix`, {
            params: { granularity, ...(asOf ? { as_of: asOf } : {}) }, headers: { 'Accept-Language': lang },
          }).pipe(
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
    // Labels, definitions and fiscal quarters come from the API in the language asked: a switch asks again.
    let asked = this.i18n.lang();
    effect(() => {
      const lang = this.i18n.lang();
      if (lang === asked) return;
      asked = lang;
      untracked(() => this.load());
    });
  }

  selectTicker(ticker: string): void {
    this.ticker.set(ticker);
    this.load();
  }

  selectAsOf(day: string | null): void {
    this.asOf.set(day || null);
    this.load();
  }

  selectGranularity(granularity: Granularity): void {
    this.granularity.set(granularity);
    this.load();
  }

  // After a stock is tracked or untracked: the wanted one if listed, else the one shown, else the first.
  reloadAssets(wanted?: string): void {
    this.loadAssets(wanted);
  }

  reload(): void {
    this.load();
  }

  private loadAssets(wanted?: string): void {
    this.state.set({ kind: 'loading' });
    this.http.get<AssetOut[]>('/api/assets').subscribe({
      next: (assets) => {
        this.assets.set(assets);
        if (assets.length === 0) return this.state.set({ kind: 'empty' });
        const listed = (ticker?: string | null) => assets.find((asset) => asset.ticker === ticker)?.ticker;
        this.selectTicker(listed(wanted) ?? listed(this.ticker()) ?? assets[0].ticker);
      },
      error: (error) => this.state.set(failure(error)),
    });
  }

  private load(): void {
    const ticker = this.ticker();
    if (!ticker) {
      if (this.state().kind === 'error') this.loadAssets();
      return;
    }
    this.requests.next({ ticker, granularity: this.granularity(), lang: this.i18n.lang(), asOf: this.asOf() });
  }
}

export function failure(error: unknown): Failure {
  const body = error instanceof HttpErrorResponse ? error.error : undefined;
  if (typeof body?.detail === 'string') {
    return { kind: 'error', code: String(body.code ?? 'unknown'), params: body.params ?? {}, detail: body.detail };
  }
  const status = String(error instanceof HttpErrorResponse ? error.status : 0);
  const detail = `The API does not answer (HTTP ${status})`;
  return { kind: 'error', code: 'api_unreachable', params: { status }, detail };
}
