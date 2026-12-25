import { Component, inject, signal } from '@angular/core';
import { Granularity } from './format';
import { Key } from './i18n';
import { Logo } from './logo';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';
import { OrderService } from './order.service';
import { ThemeService } from './theme.service';
import { TrackingService } from './tracking.service';

const GRANULARITIES: { value: Granularity; letter: string; name: Key }[] = [
  { value: 'day', letter: 'D', name: 'granularity.day' },
  { value: 'week', letter: 'W', name: 'granularity.week' },
  { value: 'month', letter: 'M', name: 'granularity.month' },
  { value: 'quarter', letter: 'Q', name: 'granularity.quarter' },
  { value: 'year', letter: 'Y', name: 'granularity.year' },
];

@Component({
  selector: 'app-toolbar',
  imports: [Logo],
  template: `
    <header class="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-line bg-panel px-4 py-3">
      <app-logo class="h-7" />
      <label class="flex items-center gap-2 text-sm text-muted">
        {{ i18n.t('toolbar.asset') }}
        <select
          class="rounded border border-line bg-surface px-2 py-1 font-mono text-ink"
          [value]="matrix.ticker() ?? ''"
          (change)="matrix.selectTicker($any($event.target).value)"
        >
          @for (asset of matrix.assets(); track asset.ticker) {
            <option [value]="asset.ticker" [selected]="asset.ticker === matrix.ticker()">{{ asset.ticker }}</option>
          }
        </select>
      </label>
      @if (current(); as asset) {
        <span class="text-sm text-muted">{{ asset.name }} · {{ asset.currency }}</span>
        @if (asset.ticker !== 'SPY') {
          <button
            type="button"
            data-untrack
            class="rounded border border-line px-2 py-1 text-sm text-muted hover:text-ink"
            (click)="untrack(asset.ticker)"
            (blur)="confirming.set(null)"
          >{{ untrackLabel(asset.ticker) }}</button>
        }
      }
      <form data-track class="flex items-center gap-1" (submit)="track($event)">
        <input
          data-track-input
          class="w-20 rounded border border-line bg-surface px-2 py-1 font-mono text-sm uppercase text-ink"
          [placeholder]="i18n.t('track.placeholder')"
          [attr.aria-label]="i18n.t('track.placeholder')"
          [value]="draft()"
          (input)="draft.set($any($event.target).value)"
        />
        <button
          type="submit"
          class="rounded border border-line px-2 py-1 text-sm text-muted hover:text-ink"
          [disabled]="tracking.state().kind === 'adding'"
        >{{ i18n.t('track.submit') }}</button>
      </form>
      <div
        class="flex overflow-hidden rounded border border-line"
        role="group"
        [attr.aria-label]="i18n.t('toolbar.granularity')"
      >
        @for (item of granularities; track item.value) {
          <button
            type="button"
            class="px-3 py-1 font-mono text-sm"
            [class]="matrix.granularity() === item.value ? 'bg-ink text-surface' : 'text-muted hover:text-ink'"
            [attr.data-granularity]="item.value"
            [attr.aria-pressed]="matrix.granularity() === item.value"
            [title]="i18n.t(item.name)"
            (click)="matrix.selectGranularity(item.value)"
          >{{ item.letter }}</button>
        }
      </div>
      <span class="hidden text-2xs text-muted 2xl:inline">{{ i18n.t('toolbar.keys') }}</span>
      <label class="flex items-center gap-2 text-sm text-muted">
        {{ i18n.t('toolbar.asOf') }}
        <input
          type="date"
          data-as-of
          class="rounded border border-line bg-surface px-2 py-1 font-mono text-ink"
          [max]="today"
          [value]="matrix.asOf() ?? ''"
          (change)="matrix.selectAsOf($any($event.target).value)"
        />
      </label>
      @if (matrix.asOf()) {
        <button
          type="button"
          data-as-of-reset
          class="rounded border border-line px-2 py-1 text-sm text-muted hover:text-ink"
          (click)="matrix.selectAsOf(null)"
        >{{ i18n.t('toolbar.today') }}</button>
      }
      <button
        type="button"
        data-order-toggle
        class="ml-auto rounded border border-line px-2 py-1 text-sm text-muted hover:text-ink"
        [attr.aria-pressed]="order.order() === 'newest-first'"
        (click)="order.toggle()"
      >{{ i18n.t(order.order() === 'newest-first' ? 'toolbar.newestFirst' : 'toolbar.oldestFirst') }}</button>
      <button
        type="button"
        data-theme-toggle
        class="rounded border border-line px-2 py-1 text-sm text-muted hover:text-ink"
        (click)="theme.toggle()"
      >{{ i18n.t(theme.theme() === 'dark' ? 'toolbar.lightTheme' : 'toolbar.darkTheme') }}</button>
      <button
        type="button"
        data-lang-toggle
        class="rounded border border-line px-2 py-1 text-sm text-muted hover:text-ink"
        [attr.lang]="i18n.lang() === 'fr' ? 'en' : 'fr'"
        [title]="i18n.t('toolbar.otherLangTitle')"
        (click)="i18n.toggle()"
      >{{ i18n.t('toolbar.otherLang') }}</button>
    </header>
  `,
})
export class Toolbar {
  protected readonly matrix = inject(MatrixService);
  protected readonly theme = inject(ThemeService);
  protected readonly order = inject(OrderService);
  protected readonly i18n = inject(I18nService);
  protected readonly tracking = inject(TrackingService);
  protected readonly draft = signal('');
  protected readonly confirming = signal<string | null>(null);

  protected track(event: Event): void {
    event.preventDefault();
    this.tracking.track(this.draft());
    this.draft.set('');
    (event.target as HTMLFormElement).reset();
  }

  protected untrackLabel(ticker: string): string {
    return this.confirming() === ticker ? this.i18n.t('track.confirm', { ticker }) : this.i18n.t('track.untrack');
  }

  // A first click asks, a second one untracks: no browser dialog.
  protected untrack(ticker: string): void {
    if (this.confirming() !== ticker) return this.confirming.set(ticker);
    this.confirming.set(null);
    this.tracking.untrack(ticker);
  }
  protected readonly today = new Date().toLocaleDateString('sv');
  protected readonly granularities = GRANULARITIES;

  protected current() {
    return this.matrix.assets().find((asset) => asset.ticker === this.matrix.ticker());
  }
}
