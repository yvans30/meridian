import { Component, inject } from '@angular/core';
import { Granularity } from './format';
import { Key } from './i18n';
import { Logo } from './logo';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';
import { OrderService } from './order.service';
import { ThemeService } from './theme.service';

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
    <header class="flex flex-wrap items-center gap-4 border-b border-line bg-panel px-4 py-3">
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
      }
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
      <span class="hidden text-2xs text-muted md:inline">{{ i18n.t('toolbar.keys') }}</span>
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
          class="rounded border border-line px-3 py-1 text-sm text-muted hover:text-ink"
          (click)="matrix.selectAsOf(null)"
        >{{ i18n.t('toolbar.today') }}</button>
      }
      <button
        type="button"
        data-order-toggle
        class="ml-auto rounded border border-line px-3 py-1 text-sm text-muted hover:text-ink"
        [attr.aria-pressed]="order.order() === 'newest-first'"
        (click)="order.toggle()"
      >{{ i18n.t(order.order() === 'newest-first' ? 'toolbar.newestFirst' : 'toolbar.oldestFirst') }}</button>
      <button
        type="button"
        data-theme-toggle
        class="rounded border border-line px-3 py-1 text-sm text-muted hover:text-ink"
        (click)="theme.toggle()"
      >{{ i18n.t(theme.theme() === 'dark' ? 'toolbar.lightTheme' : 'toolbar.darkTheme') }}</button>
      <button
        type="button"
        data-lang-toggle
        class="rounded border border-line px-3 py-1 text-sm text-muted hover:text-ink"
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
  protected readonly today = new Date().toLocaleDateString('sv');
  protected readonly granularities = GRANULARITIES;

  protected current() {
    return this.matrix.assets().find((asset) => asset.ticker === this.matrix.ticker());
  }
}
