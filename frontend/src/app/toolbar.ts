import { Component, inject } from '@angular/core';
import { Granularity } from './format';
import { MatrixService } from './matrix.service';
import { OrderService } from './order.service';
import { ThemeService } from './theme.service';

const GRANULARITIES: { value: Granularity; letter: string; name: string }[] = [
  { value: 'day', letter: 'D', name: 'Jour' },
  { value: 'week', letter: 'W', name: 'Semaine' },
  { value: 'month', letter: 'M', name: 'Mois' },
  { value: 'quarter', letter: 'Q', name: 'Trimestre' },
  { value: 'year', letter: 'Y', name: 'Année' },
];

@Component({
  selector: 'app-toolbar',
  template: `
    <header class="flex flex-wrap items-center gap-4 border-b border-line bg-panel px-4 py-3">
      <span class="text-lg font-semibold tracking-tight">Meridian</span>
      <label class="flex items-center gap-2 text-sm text-muted">
        Action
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
      <div class="flex overflow-hidden rounded border border-line" role="group" aria-label="Granularité">
        @for (item of granularities; track item.value) {
          <button
            type="button"
            class="px-3 py-1 font-mono text-sm"
            [class]="matrix.granularity() === item.value ? 'bg-ink text-surface' : 'text-muted hover:text-ink'"
            [attr.data-granularity]="item.value"
            [attr.aria-pressed]="matrix.granularity() === item.value"
            [title]="item.name"
            (click)="matrix.selectGranularity(item.value)"
          >{{ item.letter }}</button>
        }
      </div>
      <span class="hidden text-xs text-muted md:inline">touches 1–5</span>
      <button
        type="button"
        data-order-toggle
        class="ml-auto rounded border border-line px-3 py-1 text-sm text-muted hover:text-ink"
        [attr.aria-pressed]="order.order() === 'newest-first'"
        (click)="order.toggle()"
      >{{ order.order() === 'newest-first' ? 'Plus récent à gauche' : 'Plus ancien à gauche' }}</button>
      <button
        type="button"
        data-theme-toggle
        class="rounded border border-line px-3 py-1 text-sm text-muted hover:text-ink"
        (click)="theme.toggle()"
      >{{ theme.theme() === 'dark' ? 'Thème clair' : 'Thème sombre' }}</button>
    </header>
  `,
})
export class Toolbar {
  protected readonly matrix = inject(MatrixService);
  protected readonly theme = inject(ThemeService);
  protected readonly order = inject(OrderService);
  protected readonly granularities = GRANULARITIES;

  protected current() {
    return this.matrix.assets().find((asset) => asset.ticker === this.matrix.ticker());
  }
}
