import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Subject, catchError, map, of, startWith, switchMap } from 'rxjs';
import { SummaryOut } from './api/types';
import { MatrixService, failure } from './matrix.service';

export type SummaryState = { kind: 'idle' | 'loading' | 'ready' } | { kind: 'error'; detail: string };
type Step = [SummaryState, SummaryOut | null];

@Injectable({ providedIn: 'root' })
export class SummaryService {
  private readonly http = inject(HttpClient);
  private readonly matrix = inject(MatrixService);
  // A null request is a close: switchMap cancels whatever is still in flight.
  private readonly requests = new Subject<{ ticker: string; from: string; to: string } | null>();

  readonly state = signal<SummaryState>({ kind: 'idle' });
  readonly summary = signal<SummaryOut | null>(null);

  constructor() {
    this.requests
      .pipe(
        switchMap((request) => {
          if (!request) return of<Step>([{ kind: 'idle' }, null]);
          const params = { from: request.from, to: request.to };
          return this.http.get<SummaryOut>(`/api/assets/${request.ticker}/summary`, { params }).pipe(
            map((summary): Step => [{ kind: 'ready' }, summary]),
            catchError((error) => of<Step>([failure(error) as SummaryState, null])),
            startWith<Step>([{ kind: 'loading' }, null]),
          );
        }),
      )
      .subscribe(([state, summary]) => {
        this.state.set(state);
        if (summary || state.kind !== 'loading') this.summary.set(summary);
      });
  }

  show(from: string, to: string): void {
    const ticker = this.matrix.ticker();
    if (ticker) this.requests.next({ ticker, from, to });
  }

  close(): void {
    this.requests.next(null);
  }
}
