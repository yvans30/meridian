import { Component, computed, inject, output } from '@angular/core';
import { SummaryOut } from './api/types';
import { formatValue, rangeLabel, unitLabel } from './format';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';
import { SelectionService } from './selection.service';
import { SummaryService } from './summary.service';

@Component({
  selector: 'app-period-panel',
  template: `
    <aside data-panel class="border-t border-line bg-panel p-4 lg:border-l lg:border-t-0">
      <header class="mb-3 flex items-start justify-between gap-2">
        <div>
          <div class="font-semibold">{{ matrix.ticker() }}</div>
          <div class="font-mono text-sm text-muted">{{ range() }}</div>
          @if (summary.summary()?.partial) {
            <div class="text-2xs text-muted">{{ i18n.t('grid.partial') }}</div>
          }
        </div>
        <button
          type="button"
          data-close
          [attr.aria-label]="i18n.t('panel.close')"
          class="rounded px-2 text-muted hover:text-ink"
          (click)="closed.emit()"
        >✕</button>
      </header>
      @if (summary.state(); as state) {
        @if (state.kind === 'error') {
          <p role="alert" class="rounded border border-line bg-warn-bg px-3 py-2 text-sm text-warn-ink">
            {{ i18n.notice('error', state) }}
          </p>
        } @else if (!summary.summary()) {
          <p class="text-muted">{{ i18n.t('app.loading') }}</p>
        }
      }
      @if (summary.summary(); as data) {
        <div class="transition-opacity" [class.opacity-50]="summary.state().kind === 'loading'">
          <dl class="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1 font-mono text-sm">
            <dt class="font-sans text-muted">{{ i18n.t('panel.return') }}</dt>
            <dd data-field="return" class="text-right">{{ percent('return', data.return) }}</dd>
            <dt class="font-sans text-muted">S&P 500</dt>
            <dd data-field="benchmark" class="text-right">{{ percent('return', data.benchmark_return) }}</dd>
            <dt class="font-sans text-muted">{{ i18n.t('panel.spread') }}</dt>
            <dd data-field="spread" class="text-right" [class]="spreadClass(data.spread)">{{ spread(data.spread) }}</dd>
          </dl>
          <h3 class="mb-1 mt-4 text-2xs tracking-wider text-muted">{{ i18n.t('group.macro') }}</h3>
          <table class="w-full font-mono text-sm">
            @for (row of data.macro; track row.key) {
              <tr [attr.data-macro]="row.key">
                <th class="py-0.5 text-left font-sans font-normal text-muted" [attr.title]="row.description">
                  {{ row.label }} {{ unit(row.unit) }}
                </th>
                <td class="text-right">
                  {{ show(row.key, row.unit, row.before) }} → {{ show(row.key, row.unit, row.after) }}
                </td>
              </tr>
            }
          </table>
          @if (data.fundamentals.length > 0) {
            <section data-fundamentals-block>
              <h3 class="mb-1 mt-4 text-2xs tracking-wider text-muted">{{ i18n.t('panel.twelveMonths') }}</h3>
              <table class="w-full font-mono text-sm">
                @for (row of data.fundamentals; track row.key) {
                  <tr [attr.data-fundamental]="row.key">
                    <th class="py-0.5 text-left font-sans font-normal text-muted" [attr.title]="row.description">
                      {{ row.label }} {{ unit(row.unit) }}
                    </th>
                    <td class="whitespace-nowrap text-right">
                      {{ show(row.key, row.unit, row.before) }} → {{ show(row.key, row.unit, row.after) }}
                    </td>
                  </tr>
                }
              </table>
              <h3 class="mb-1 mt-4 text-2xs tracking-wider text-muted">{{ i18n.t('panel.filings') }}</h3>
              @for (filing of data.filings; track filing.published_at + filing.label) {
                <div data-filing class="mb-2">
                  <div data-filing-title class="font-sans text-sm">
                    {{ filing.label ? filing.label + ' · ' : ''
                    }}{{ i18n.t('mark.filed', { date: filing.published_at }) }}
                  </div>
                  <table class="w-full font-mono text-sm">
                    @for (metric of filing.metrics; track metric.key) {
                      <tr [attr.data-metric]="metric.key">
                        <th
                          class="py-0.5 pl-3 text-left font-sans font-normal text-muted"
                          [attr.title]="metric.description"
                        >
                          {{ metric.label }} {{ unit(metric.unit) }}
                        </th>
                        <td class="whitespace-nowrap text-right">{{ figure(metric) }}</td>
                      </tr>
                    }
                  </table>
                </div>
              } @empty {
                <p data-no-filing class="text-sm text-muted">{{ i18n.t('panel.noFiling') }}</p>
              }
            </section>
          }
          @if (data.warnings.length > 0) {
            <ul
              data-warnings
              class="mt-4 rounded border-l-2 border-dotted border-warn-ink bg-warn-bg px-3 py-2 text-sm text-warn-ink"
            >
              @for (warning of data.warnings; track $index) {
                <li><span data-warn-marker aria-hidden="true" class="mr-1 font-mono">~</span>{{
                  i18n.notice('warning', warning)
                }}</li>
              }
            </ul>
          }
        </div>
      }
    </aside>
  `,
})
export class PeriodPanel {
  protected readonly matrix = inject(MatrixService);
  protected readonly summary = inject(SummaryService);
  private readonly selection = inject(SelectionService);
  protected readonly i18n = inject(I18nService);
  readonly closed = output<void>();

  protected readonly range = computed(() => {
    const range = this.selection.range();
    const periods = this.selection.periods();
    if (!range || !periods[range.last]) return '';
    const starts = periods.slice(range.first, range.last + 1).map((period) => period.start).sort();
    return rangeLabel(this.matrix.granularity(), starts[0], starts.at(-1)!);
  });

  protected percent(key: string, value: number | null): string {
    return value === null ? '—' : `${formatValue(key, 'percent', value, this.i18n.lang())} ${unitLabel('percent')}`;
  }

  protected spread(value: number | null): string {
    return value === null ? '—' : `${formatValue('spread', 'percent', value, this.i18n.lang())} ${unitLabel('points')}`;
  }

  protected spreadClass(value: number | null): string {
    if (value === null) return '';
    return value >= 0 ? 'text-up-ink' : 'text-down-ink';
  }

  protected unit(unit: string): string {
    return unitLabel(unit, this.i18n.lang());
  }

  protected figure(metric: SummaryOut['filings'][number]['metrics'][number]): string {
    const value = this.show(metric.key, metric.unit, metric.value);
    if (metric.value === null || metric.change === null) return value;
    return `${value} (${this.show(`${metric.key}_yoy`, 'percent', metric.change)} ${unitLabel('percent')})`;
  }

  protected show(key: string, unit: string, value: number | null): string {
    return formatValue(key, unit, value, this.i18n.lang());
  }
}
