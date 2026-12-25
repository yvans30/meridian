import { Component, HostListener, computed, inject } from '@angular/core';
import { MatrixOut } from './api/types';
import {
  Granularity, Group, coverage, formatValue, groupOf, intensity, isDetail, markTitle, periodLabel, unitLabel,
} from './format';
import { FundamentalsService } from './fundamentals.service';
import { I18nService } from './i18n.service';
import { MatrixService } from './matrix.service';
import { OrderService } from './order.service';
import { SelectionService } from './selection.service';
import { SummaryService } from './summary.service';

type Row = MatrixOut['rows'][number];
type Mark = Row['marks'][number];

const GROUP_ORDER: Group[] = ['performance', 'market', 'fundamentals', 'macro', 'other'];
const HEAT_CLASS: Record<string, string> = {
  'low-up': 'bg-heat-low-up',
  'medium-up': 'bg-heat-mid-up',
  'strong-up': 'bg-heat-strong-up text-on-strong',
  'low-down': 'bg-heat-low-down',
  'medium-down': 'bg-heat-mid-down',
  'strong-down': 'bg-heat-strong-down text-on-strong',
};

@Component({
  selector: 'app-matrix-grid',
  template: `
    @if (view(); as data) {
      @if (marked()) {
        <p data-legend class="px-3 pb-2 font-sans text-2xs text-muted">
          <strong class="font-bold text-ink">{{ i18n.t('grid.legendBold') }}</strong>
          {{ i18n.t('grid.legendText') }} <span class="text-faint">—</span> {{ i18n.t('grid.legendNone') }}
        </p>
      }
      <div class="max-h-[calc(100vh-10rem)] overflow-auto" [class.select-none]="selection.dragging()">
        <table
          class="w-full border-collapse font-mono text-sm transition-opacity"
          [class.opacity-50]="busy()"
          [attr.aria-busy]="busy()"
        >
          <thead>
            <tr>
              <th class="sticky left-0 top-0 z-20 bg-surface px-3 py-2 text-left font-sans font-medium text-muted">
                {{ i18n.t('grid.metric') }}
              </th>
              @for (period of data.periods; track period.start; let column = $index) {
                <th
                  data-period
                  class="sticky top-0 z-10 cursor-pointer whitespace-nowrap bg-surface px-3 py-2 text-right font-medium
                    text-muted"
                  [class.select-overlay]="selected(column)"
                  [attr.data-selected]="selected(column) ? '' : null"
                  tabindex="0"
                  (mousedown)="begin($event, column)"
                  (mouseenter)="enter($event, column)"
                  (pointerdown)="press($event)"
                  (pointerup)="tap($event, column)"
                  (keydown.enter)="choose($event, column)"
                  (keydown.space)="choose($event, column)"
                >
                  {{ label(data.granularity, period.start) }}{{ period.partial ? '*' : '' }}
                  @if (period.partial) {
                    <span class="block font-sans text-2xs font-normal">{{ i18n.t('grid.partial') }}</span>
                  }
                </th>
              }
            </tr>
          </thead>
          <tbody>
            @for (group of groups(); track group.name) {
              <tr data-group>
                <th
                  [attr.colspan]="data.periods.length + 1"
                  class="bg-panel px-3 py-1 text-left font-sans text-2xs tracking-wider text-muted"
                >
                  {{ i18n.t(group.label) }}
                  @if (group.name === 'fundamentals') {
                    <button
                      type="button"
                      data-details-toggle
                      class="ml-4 cursor-pointer font-sans text-2xs text-muted underline"
                      [attr.aria-expanded]="fundamentals.details()"
                      (click)="fundamentals.toggle()"
                    >{{ i18n.t('grid.details') }} {{ fundamentals.details() ? '▾' : '▸' }}</button>
                  }
                </th>
              </tr>
              @if (group.name === 'fundamentals') {
                <tr>
                  <td
                    data-fundamentals-note
                    [attr.colspan]="data.periods.length + 1"
                    class="px-3 py-1 font-sans text-2xs text-muted"
                  >
                    {{ i18n.t('grid.note') }}
                    @if (data.granularity === 'year') {
                      <span data-yearly-note class="block">{{ i18n.t('grid.yearlyNote') }}</span>
                    }
                  </td>
                </tr>
              }
              @for (row of group.rows; track row.key) {
                <tr [attr.data-row]="row.key" class="border-b border-line">
                  <th
                    class="sticky left-0 whitespace-nowrap bg-surface px-3 py-0 text-left font-sans font-normal"
                    [class]="rowClass(row.key, data.granularity)"
                    [attr.title]="row.description"
                  >
                    {{ row.label }} <span class="text-muted">{{ unit(row.unit) }}</span>
                  </th>
                  @for (value of row.values; track $index; let column = $index) {
                    <td
                      class="whitespace-nowrap px-3 py-0 text-right"
                      [class]="cellClass(row, value, data.granularity, row.marks[column])"
                      [attr.data-new]="row.marks[column]?.is_new ? '' : null"
                      [attr.data-carried]="row.marks[column] && !row.marks[column]!.is_new ? '' : null"
                      [attr.title]="title(row.marks[column], data.periods[column])"
                      [class.select-overlay]="selected(column)"
                      [attr.data-selected]="selected(column) ? '' : null"
                      [attr.data-heat]="row.key === 'return' ? heat(data.granularity, value) : null"
                  >
                    <span data-value>{{ show(row, value) }}</span>
                    @if (cover(row.marks[column], data.granularity); as covered) {
                      <span data-coverage class="block font-sans text-2xs font-normal text-muted">{{
                        covered
                      }}</span>
                    }
                    @if (row.marks[column]; as mark) {
                      <span class="sr-only">{{ i18n.t(mark.is_new ? 'grid.newValue' : 'grid.carriedValue') }}</span>
                    }
                  </td>
                  }
                </tr>
              }
            }
          </tbody>
        </table>
      </div>
    }
  `,
})
export class MatrixGrid {
  protected readonly matrix = inject(MatrixService);
  protected readonly selection = inject(SelectionService);
  protected readonly fundamentals = inject(FundamentalsService);
  private readonly order = inject(OrderService);
  private readonly summary = inject(SummaryService);
  protected readonly i18n = inject(I18nService);
  protected readonly busy = computed(() => this.matrix.state().kind === 'loading');
  // The API is oldest first; the view follows the order the user picked.
  protected readonly view = computed<MatrixOut | null>(() => {
    const data = this.matrix.matrix();
    if (!data) return null;
    // An API started before marks existed sends none: the grid draws plain cells rather than nothing.
    const rows = data.rows.map((row) => ({ ...row, marks: row.marks ?? [] }));
    if (this.order.order() === 'oldest-first') return { ...data, rows };
    const reversed = rows.map((row) => ({
      ...row, values: [...row.values].reverse(), marks: [...row.marks].reverse(),
    }));
    return { ...data, periods: [...data.periods].reverse(), rows: reversed };
  });
  protected readonly groups = computed(() => {
    const showDetails = this.fundamentals.details();
    const granularity = this.view()?.granularity ?? 'month';
    const rows = (this.view()?.rows ?? []).filter((row) => showDetails || !isDetail(row.key, granularity));
    return GROUP_ORDER.map((name) => ({
      name, label: `group.${name}` as const, rows: rows.filter((row) => groupOf(row.key) === name),
    })).filter((group) => group.rows.length > 0);
  });

  protected selected(column: number): boolean {
    const range = this.selection.range();
    return !!range && column >= range.first && column <= range.last;
  }

  protected begin(event: MouseEvent, column: number): void {
    // The old grid stays on screen while a new one loads: its columns are not the ones the selection would name.
    if (event.button !== 0 || this.busy()) return;
    event.preventDefault();
    this.selection.begin(column);
  }

  protected enter(event: MouseEvent, column: number): void {
    // A release that never reached the page (context menu, window left) must not leave the drag stuck.
    if (this.selection.dragging() && !(event.buttons & 1)) this.release();
    else this.selection.extend(column);
  }

  private pressedAt: number | null = null;

  protected press(event: PointerEvent): void {
    if (event.pointerType !== 'touch') return;
    // Cancelling the touch keeps the browser from replaying it as a mouse drag; scrolling is left to touch-action.
    event.preventDefault();
    this.pressedAt = event.clientX;
  }

  protected tap(event: PointerEvent, column: number): void {
    if (event.pointerType !== 'touch' || this.pressedAt === null) return;
    const moved = Math.abs(event.clientX - this.pressedAt);
    this.pressedAt = null;
    if (moved <= 10) this.pick(column);
  }

  protected choose(event: Event, column: number): void {
    event.preventDefault();
    this.pick(column);
  }

  private pick(column: number): void {
    if (this.busy()) return;
    this.selection.pick(column);
    this.request();
  }

  @HostListener('document:mouseup')
  protected release(): void {
    if (!this.selection.dragging()) return;
    this.selection.end();
    this.request();
  }

  private request(): void {
    const range = this.selection.range();
    const periods = this.view()?.periods;
    if (!range || !periods?.[range.last]) return;
    // By date, not by position: the columns may run either way.
    const shown = periods.slice(range.first, range.last + 1);
    this.summary.show(shown.map((period) => period.start).sort()[0], shown.map((period) => period.end).sort().at(-1)!);
  }

  protected readonly detail = isDetail;

  // Detail rows sit under their amount, smaller and on the compact row height of the brand.
  protected rowClass(key: string, granularity: Granularity): string {
    return isDetail(key, granularity) ? 'h-(--row-h-compact) pl-8 text-2xs' : 'h-(--row-h)';
  }
  protected readonly marked = computed(() => !!this.view()?.rows.some((row) => row.marks.some((mark) => mark)));
  protected label = periodLabel;

  protected unit(unit: string): string {
    return unitLabel(unit, this.i18n.lang());
  }

  protected cover(mark: Mark | undefined, granularity: Granularity): string | null {
    return coverage(mark, granularity, this.i18n.lang());
  }

  protected show(row: Row, value: number | null): string {
    return formatValue(row.key, row.unit, value, this.i18n.lang());
  }

  protected heat(granularity: Granularity, value: number | null): string {
    if (value === null) return 'none';
    return `${intensity(granularity, value)}-${value >= 0 ? 'up' : 'down'}`;
  }

  private today(): string {
    const now = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  }

  protected title(mark: Mark | undefined, period: MatrixOut['periods'][number]): string | null {
    if (!mark) return null;
    return markTitle(mark, period.partial ? this.today() : period.end, this.i18n.lang());
  }

  protected cellClass(row: Row, value: number | null, granularity: Granularity, mark?: Mark): string {
    if (value === null) return 'text-faint';
    if (mark) return mark.is_new ? 'font-bold border-l-2 border-new-mark' : 'text-muted';
    if (row.key === 'return') return HEAT_CLASS[this.heat(granularity, value)] ?? '';
    if (row.key === 'spread') return value >= 0 ? 'text-up-ink' : 'text-down-ink';
    return '';
  }
}
