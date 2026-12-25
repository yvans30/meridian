import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Granularity } from './format';
import { MatrixService } from './matrix.service';
import { OrderService } from './order.service';
import { SelectionService } from './selection.service';

describe('SelectionService', () => {
  const ticker = signal<string | null>('NFLX');
  const granularity = signal<Granularity>('month');
  let selection: SelectionService;

  beforeEach(() => {
    ticker.set('NFLX');
    granularity.set('month');
    const matrix = { ticker, granularity, asOf: signal(null) };
    TestBed.configureTestingModule({ providers: [{ provide: MatrixService, useValue: matrix }] });
    selection = TestBed.inject(SelectionService);
    TestBed.tick();
  });

  it('selects a single column on a click', () => {
    selection.begin(3);
    selection.end();
    expect(selection.range()).toEqual({ first: 3, last: 3 });
  });

  it('keeps first before last when dragging right to left', () => {
    selection.begin(7);
    selection.extend(2);
    selection.end();
    expect(selection.range()).toEqual({ first: 2, last: 7 });
  });

  it('lights the range while dragging and reports it', () => {
    selection.begin(1);
    selection.extend(4);
    expect(selection.dragging()).toBe(true);
    expect(selection.range()).toEqual({ first: 1, last: 4 });
  });

  it('ignores extend and end without begin', () => {
    selection.extend(3);
    selection.end();
    expect(selection.range()).toBeNull();
    expect(selection.dragging()).toBe(false);
  });

  it('ignores extend after the drag ended', () => {
    selection.begin(1);
    selection.end();
    selection.extend(5);
    expect(selection.range()).toEqual({ first: 1, last: 1 });
  });

  it('ends the drag once even if end is called twice', () => {
    selection.begin(1);
    selection.end();
    selection.end();
    expect(selection.dragging()).toBe(false);
  });

  it('forgets the range when the granularity or the ticker changes', () => {
    selection.begin(1);
    selection.end();
    granularity.set('week');
    expect(selection.range()).toBeNull();
    TestBed.tick();
    granularity.set('month');
    TestBed.tick();
    expect(selection.range()).toBeNull();
    selection.begin(1);
    selection.end();
    ticker.set('SPY');
    TestBed.tick();
    expect(selection.range()).toBeNull();
  });

  it('drops the selection when the order changes', () => {
    selection.begin(2);
    selection.end();
    TestBed.inject(OrderService).toggle();
    expect(selection.range()).toBeNull();
  });

  it('picks a start then an end, and starts over on a third pick', () => {
    const service = selection;
    service.pick(8);
    expect(service.range()).toEqual({ first: 8, last: 8 });
    service.pick(3);
    expect(service.range()).toEqual({ first: 3, last: 8 });
    service.pick(5);
    expect(service.range()).toEqual({ first: 5, last: 5 });
  });

  it('does not extend a dragged range on the next pick', () => {
    const service = selection;
    service.begin(2);
    service.end();
    service.pick(6);
    expect(service.range()).toEqual({ first: 6, last: 6 });
  });

  it('clears on demand', () => {
    selection.begin(1);
    selection.end();
    selection.clear();
    expect(selection.range()).toBeNull();
  });
});
