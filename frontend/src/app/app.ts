import { Component, HostListener, inject } from '@angular/core';
import { Granularity } from './format';
import { MatrixGrid } from './matrix-grid';
import { MatrixService } from './matrix.service';
import { Toolbar } from './toolbar';
import { Warnings } from './warnings';

const KEYS: Record<string, Granularity> = { '1': 'day', '2': 'week', '3': 'month', '4': 'quarter', '5': 'year' };
const TYPING = new Set(['SELECT', 'INPUT', 'TEXTAREA']);

@Component({
  selector: 'app-root',
  imports: [Toolbar, Warnings, MatrixGrid],
  template: `
    <app-toolbar />
    @switch (matrix.state().kind) {
      @case ('error') {
        <p role="alert" class="m-4 rounded border border-line bg-warn-bg px-4 py-3 text-warn-ink">{{ detail() }}</p>
      }
      @case ('empty') {
        <p class="m-4 text-muted">
          Aucune action suivie. Ajoute-en une avec
          <code class="font-mono text-ink">python -m meridian.market add TICKER</code>, puis recharge la page.
        </p>
      }
      @case ('loading') {
        @if (!matrix.matrix()) {
          <p class="m-4 text-muted">Chargement…</p>
        }
      }
    }
    @if (matrix.state().kind === 'ready' || matrix.state().kind === 'loading') {
      <app-warnings />
      <app-matrix-grid />
    }
  `,
})
export class App {
  protected readonly matrix = inject(MatrixService);

  protected detail(): string {
    const state = this.matrix.state();
    return state.kind === 'error' ? state.detail : '';
  }

  @HostListener('document:keydown', ['$event'])
  protected onKey(event: KeyboardEvent): void {
    const granularity = KEYS[/^(Digit|Numpad)([1-5])$/.exec(event.code)?.[2] ?? event.key];
    if (!granularity || event.ctrlKey || event.metaKey || event.altKey) return;
    if (TYPING.has((event.target as HTMLElement).tagName)) return;
    this.matrix.selectGranularity(granularity);
  }
}
