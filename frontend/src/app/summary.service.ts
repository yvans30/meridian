import { HttpClient } from '@angular/common/http';
import { Injectable, effect, inject, signal, untracked } from '@angular/core';
import { Subject, catchError, map, of, startWith, switchMap } from 'rxjs';
import { SummaryOut } from './api/types';
import { I18nService } from './i18n.service';
import { Failure, MatrixService, failure } from './matrix.service';

export type SummaryState = { kind: 'idle' | 'loading' | 'ready' } | Failure;
type Step = [SummaryState, SummaryOut | null];

@Injectable({ providedIn: 'root' })
export class SummaryService {
  private readonly http = inject(HttpClient);
  private readonly matrix = inject(MatrixService);
  private readonly i18n = inject(I18nService);
  // A null request is a close: switchMap cancels whatever is still in flight.
  private readonly requests = new Subject<{ ticker: string; from: string; to: string; lang: string } | null>();
  private last: { from: string; to: string } | null = null;

  readonly state = signal<SummaryState>({ kind: 'idle' });
  readonly summary = signal<SummaryOut | null>(null);

  constructor() {
    this.requests
      .pipe(
        switchMap((request) => {
          if (!request) return of<Step>([{ kind: 'idle' }, null]);
          const asOf = this.matrix.asOf();
          const params: Record<string, string> = { from: request.from, to: request.to };
          if (asOf) params['as_of'] = asOf;
          const headers = { 'Accept-Language': request.lang };
          return this.http.get<SummaryOut>(`/api/assets/${request.ticker}/summary`, { params, headers }).pipe(
            map((summary): Step => [{ kind: 'ready' }, summary]),
            catchError((error) => of<Step>([failure(error), null])),
            startWith<Step>([{ kind: 'loading' }, null]),
          );
        }),
      )
      .subscribe(([state, summary]) => {
        this.state.set(state);
        if (summary || state.kind !== 'loading') this.summary.set(summary);
      });
    let asked = this.i18n.lang();
    effect(() => {
      const lang = this.i18n.lang();
      if (lang === asked) return;
      asked = lang;
      untracked(() => this.last && this.show(this.last.from, this.last.to));
    });
  }

  show(from: string, to: string): void {
    const ticker = this.matrix.ticker();
    this.last = { from, to };
    if (ticker) this.requests.next({ ticker, from, to, lang: this.i18n.lang() });
  }

  close(): void {
    this.last = null;
    this.requests.next(null);
  }
}
