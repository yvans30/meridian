import { Component, HostListener, effect, inject } from '@angular/core';
import { Granularity } from './format';
import { I18nService } from './i18n.service';
import { MatrixGrid } from './matrix-grid';
import { MatrixService } from './matrix.service';
import { PeriodPanel } from './period-panel';
import { SelectionService } from './selection.service';
import { SummaryService } from './summary.service';
import { Toolbar } from './toolbar';
import { TrackingService } from './tracking.service';
import { Warnings } from './warnings';

const KEYS: Record<string, Granularity> = { '1': 'day', '2': 'week', '3': 'month', '4': 'quarter', '5': 'year' };
const TYPING = new Set(['SELECT', 'INPUT', 'TEXTAREA']);

@Component({
  selector: 'app-root',
  imports: [Toolbar, Warnings, MatrixGrid, PeriodPanel],
  template: `
    <app-toolbar />
    @switch (tracking.state().kind) {
      @case ('error') {
        <p
          data-track-error
          role="alert"
          class="flex items-center gap-3 border-b border-line bg-warn-bg px-4 py-2 text-sm text-warn-ink"
        >
          <span data-warn-marker aria-hidden="true" class="font-mono">~</span>{{ trackingMessage() }}
          <button type="button" class="ml-auto underline" (click)="tracking.dismiss()">{{
            i18n.t('track.dismiss')
          }}</button>
        </p>
      }
      @case ('idle') {}
      @default {
        <p data-track-status role="status" class="flex items-center gap-3 border-b border-line px-4 py-2 text-sm
          text-muted">
          {{ trackingMessage() }}
          @if (tracking.state().kind === 'filings-failed') {
            <button type="button" class="ml-auto underline" (click)="tracking.dismiss()">{{
              i18n.t('track.dismiss')
            }}</button>
          }
        </p>
      }
    }
    @switch (matrix.state().kind) {
      @case ('error') {
        <p role="alert" class="m-4 rounded border border-line bg-warn-bg px-4 py-3 text-warn-ink">{{ detail() }}</p>
      }
      @case ('empty') {
        <p class="m-4 text-muted">
          {{ i18n.t('app.emptyBefore') }}
          <code class="font-mono text-ink">python -m meridian.market add TICKER</code>{{ i18n.t('app.emptyAfter') }}
        </p>
      }
      @case ('loading') {
        @if (!matrix.matrix()) {
          <p class="m-4 text-muted">{{ i18n.t('app.loading') }}</p>
        }
      }
    }
    @if (matrix.state().kind === 'ready' || matrix.state().kind === 'loading') {
      @if (matrix.asOf(); as day) {
        <p
          data-as-of-banner
          role="status"
          class="border-b border-l-2 border-line border-l-selection bg-select-bg px-4 py-2 text-sm text-ink"
        >{{ i18n.t('toolbar.asOfBanner', { date: day }) }}</p>
      }
      <app-warnings />
      <div class="flex flex-col lg:flex-row">
        <div class="min-w-0 flex-1"><app-matrix-grid /></div>
        @if (selection.range() && (!selection.dragging() || summary.state().kind !== 'idle')) {
          <app-period-panel
            class="fixed inset-x-0 bottom-0 z-30 max-h-[60vh] overflow-y-auto shadow-lg lg:static lg:z-auto
              lg:max-h-none lg:w-96 lg:shrink-0 lg:overflow-visible lg:shadow-none"
            (closed)="selection.clear()"
          />
        }
      </div>
    }
  `,
})
export class App {
  protected readonly matrix = inject(MatrixService);
  protected readonly selection = inject(SelectionService);
  protected readonly summary = inject(SummaryService);
  protected readonly i18n = inject(I18nService);
  protected readonly tracking = inject(TrackingService);

  protected trackingMessage(): string {
    const state = this.tracking.state();
    switch (state.kind) {
      case 'error': return this.i18n.notice('error', state);
      case 'adding': return this.i18n.t('track.adding', { ticker: state.ticker });
      case 'filings': return this.i18n.t('track.filings', { ticker: state.ticker });
      case 'filings-failed': return this.i18n.t('track.filingsFailed', { ticker: state.ticker });
      default: return '';
    }
  }

  constructor() {
    effect(() => {
      if (!this.selection.range()) this.summary.close();
    });
  }

  protected detail(): string {
    const state = this.matrix.state();
    return state.kind === 'error' ? this.i18n.notice('error', state) : '';
  }

  @HostListener('document:keydown', ['$event'])
  protected onKey(event: KeyboardEvent): void {
    if (event.key === 'Escape') return this.selection.clear();
    const granularity = KEYS[/^(Digit|Numpad)([1-5])$/.exec(event.code)?.[2] ?? event.key];
    if (!granularity || event.ctrlKey || event.metaKey || event.altKey) return;
    if (TYPING.has((event.target as HTMLElement).tagName)) return;
    this.matrix.selectGranularity(granularity);
  }
}
