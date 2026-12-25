import { Injectable, computed, effect, inject, signal, untracked } from '@angular/core';
import { MatrixService } from './matrix.service';
import { OrderService } from './order.service';

export interface Range {
  first: number;
  last: number;
}

interface Selection {
  context: string;
  anchor: number;
  current: number;
  picking?: boolean;
}

@Injectable({ providedIn: 'root' })
export class SelectionService {
  private readonly matrix = inject(MatrixService);
  private readonly order = inject(OrderService);
  private readonly selection = signal<Selection | null>(null);

  readonly dragging = signal(false);
  // The periods as the grid lays them out: the range indices point into this list.
  readonly periods = computed(() => {
    const periods = this.matrix.matrix()?.periods ?? [];
    return this.order.order() === 'oldest-first' ? periods : [...periods].reverse();
  });
  // The columns change with the asset and the granularity: the selection is dropped, and hidden until it is.
  readonly range = computed<Range | null>(() => {
    const selection = this.selection();
    if (!selection || selection.context !== this.context()) return null;
    const [first, last] = [selection.anchor, selection.current].sort((a, b) => a - b);
    return { first, last };
  });

  constructor() {
    effect(() => {
      this.context();
      untracked(() => this.clear());
    });
  }

  begin(index: number): void {
    this.selection.set({ context: this.context(), anchor: index, current: index });
    this.dragging.set(true);
  }

  extend(index: number): void {
    if (!this.dragging()) return;
    this.selection.update((selection) => selection && { ...selection, current: index });
  }

  // Without a mouse to drag, a first pick sets the start and a second one the end.
  pick(index: number): void {
    const selection = this.selection();
    if (selection?.picking && selection.context === this.context()) {
      this.selection.set({ ...selection, current: index, picking: false });
    } else {
      this.selection.set({ context: this.context(), anchor: index, current: index, picking: true });
    }
  }

  end(): void {
    this.dragging.set(false);
  }

  clear(): void {
    this.selection.set(null);
    this.dragging.set(false);
  }

  private context(): string {
    return `${this.matrix.ticker()}/${this.matrix.granularity()}/${this.order.order()}/${this.matrix.asOf()}`;
  }
}
