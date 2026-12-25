import {
  coverage, formatValue, groupOf, intensity, isDetail, markTitle, periodLabel, rangeLabel, unitLabel,
} from './format';

describe('formatValue', () => {
  it('shows signs on return and spread only, with a real minus', () => {
    expect(formatValue('return', 'percent', 20)).toBe('+20,00');
    expect(formatValue('return', 'percent', -3.8486)).toBe('−3,85');
    expect(formatValue('spread', 'points', -4.0436)).toBe('−4,0');
    expect(formatValue('us10y', 'percent', 4.02)).toBe('4,02');
    expect(formatValue('close', 'usd', 107.58)).toBe('107,58');
  });

  it('never shows a signed zero', () => {
    expect(formatValue('return', 'percent', -0.004)).toBe('0,00');
    expect(formatValue('return', 'percent', 0.004)).toBe('0,00');
  });

  it('shows volume in millions and a missing value as a dash', () => {
    expect(formatValue('volume', 'shares', 1021014340)).toBe('1021,0');
    expect(formatValue('volume', 'shares', 12000)).toBe('0,0');
    expect(formatValue('return', 'percent', null)).toBe('—');
  });
});

describe('fundamentals formats', () => {
  it('shows company amounts in millions with a thin no-break space', () => {
    expect(formatValue('revenue', 'usd_total', 11_510_310_000)).toBe('11\u202f510');
    expect(formatValue('revenue', 'usd_total', -2_500_000)).toBe('−3');
    expect(formatValue('revenue', 'usd_total', 0)).toBe('0');
  });

  it('signs year-over-year changes and leaves the margin unsigned', () => {
    expect(formatValue('revenue_yoy', 'percent', 17.61)).toBe('+17,61');
    expect(formatValue('revenue_yoy', 'percent', -3.2)).toBe('−3,20');
    expect(formatValue('operating_margin_ttm', 'percent', 20.5)).toBe('20,50');
    expect(formatValue('revenue', 'usd_total', null)).toBe('—');
  });

  it('puts all 22 rows in their own group and tells the details apart', () => {
    expect(groupOf('capex_ttm')).toBe('fundamentals');
    expect(groupOf('operating_margin_ttm')).toBe('fundamentals');
    expect(groupOf('eps_diluted')).toBe('fundamentals');
    expect(groupOf('volume')).toBe('market');
    expect(['revenue_ttm', 'net_income_yoy', 'operating_margin_ttm'].every((key) => isDetail(key))).toBe(true);
    expect(['revenue', 'eps_diluted', 'free_cash_flow'].some((key) => isDetail(key))).toBe(false);
  });
});

describe('yearly view rules', () => {
  const mark = { label: 'T3 2025', published_at: '2025-10-22', is_new: false };

  it('folds the quarterly amounts and keeps the twelve-month rows in the yearly view', () => {
    expect(isDetail('revenue', 'year')).toBe(true);
    expect(isDetail('revenue_yoy', 'year')).toBe(true);
    expect(isDetail('revenue_ttm', 'year')).toBe(false);
    expect(isDetail('operating_margin_ttm', 'year')).toBe(false);
    expect(isDetail('revenue', 'quarter')).toBe(false);
    expect(isDetail('revenue_ttm', 'month')).toBe(true);
  });

  it('writes the fiscal period covered only in the quarterly and yearly views', () => {
    expect(coverage(mark, 'quarter')).toBe('T3 2025');
    expect(coverage(mark, 'year')).toBe('à fin T3 2025');
    expect(coverage(mark, 'month')).toBeNull();
    expect(coverage({ ...mark, label: null }, 'year')).toBeNull();
    expect(coverage(null, 'year')).toBeNull();
  });
});

describe('markTitle', () => {
  const mark = { label: 'T4 2025', published_at: '2026-01-23', is_new: true };

  it('gives the fiscal period, the filing date and its age at the end of the column', () => {
    expect(markTitle(mark, '2026-02-28')).toBe('T4 2025 · publié le 2026-01-23 (il y a 36 jours)');
  });

  it('omits the period without a label and counts a single day in the singular', () => {
    expect(markTitle({ ...mark, label: null }, '2026-01-24')).toBe('publié le 2026-01-23 (il y a 1 jour)');
  });

  it('never shows a negative age for a filing published inside the column', () => {
    expect(markTitle(mark, '2026-01-23')).toBe('T4 2025 · publié le 2026-01-23 (il y a 0 jour)');
  });
});

describe('English formats', () => {
  it('writes numbers with a decimal point and a thousands comma', () => {
    expect(formatValue('revenue', 'usd_total', 11_510_310_000, 'en')).toBe('11,510');
    expect(formatValue('return', 'percent', -3.8486, 'en')).toBe('−3.85');
    expect(formatValue('close', 'usd', 107.58, 'en')).toBe('107.58');
    expect(formatValue('revenue', 'usd_total', 11_510_310_000)).toBe('11\u202f510');
    expect(formatValue('close', 'usd', 107.58)).toBe('107,58');
  });

  it('writes the filing age, the coverage and the units in English', () => {
    const mark = { label: 'Q4 2025', published_at: '2026-01-23', is_new: true };
    expect(markTitle(mark, '2026-02-28', 'en')).toBe('Q4 2025 · filed on 2026-01-23 (36 days ago)');
    expect(markTitle(mark, '2026-01-24', 'en')).toBe('Q4 2025 · filed on 2026-01-23 (1 day ago)');
    expect(markTitle(mark, '2026-01-23', 'en')).toBe('Q4 2025 · filed on 2026-01-23 (0 days ago)');
    expect(coverage(mark, 'year', 'en')).toBe('as of end Q4 2025');
    expect(unitLabel('usd_total', 'en')).toBe('$M');
  });
});

describe('unitLabel', () => {
  it('shortens the units of the API', () => {
    const units = ['usd', 'usd_total', 'percent', 'points', 'shares'];
    expect(units.map((unit) => unitLabel(unit))).toEqual(['$', 'M$', '%', 'pts', 'M']);
  });
});

describe('periodLabel', () => {
  it('labels periods by granularity, with ISO weeks', () => {
    expect(periodLabel('month', '2026-03-01')).toBe('2026-03');
    expect(periodLabel('day', '2026-03-12')).toBe('2026-03-12');
    expect(periodLabel('quarter', '2026-04-01')).toBe('2026-Q2');
    expect(periodLabel('year', '2026-01-01')).toBe('2026');
    expect(periodLabel('week', '2026-03-09')).toBe('2026-W11');
    expect(periodLabel('week', '2025-12-29')).toBe('2026-W01');
    expect(periodLabel('week', '2024-12-30')).toBe('2025-W01');
  });
});

describe('groupOf', () => {
  it('groups rows and keeps unknown ones visible', () => {
    expect(groupOf('spread')).toBe('performance');
    expect(groupOf('volume')).toBe('market');
    expect(groupOf('inflation')).toBe('macro');
    expect(groupOf('something_new')).toBe('other');
  });
});

describe('intensity', () => {
  it('grades the intensity of a return by absolute value, boundaries included', () => {
    expect(intensity('month', 4.99)).toBe('low');
    expect(intensity('month', -5)).toBe('medium');
    expect(intensity('month', 14.99)).toBe('medium');
    expect(intensity('month', 15)).toBe('strong');
    expect(intensity('day', 4)).toBe('strong');
    expect(intensity('year', 0)).toBe('low');
    expect(intensity('month', null)).toBe('none');
  });
});

describe('rangeLabel', () => {
  it('labels a range with arrows, or one label for a single column', () => {
    expect(rangeLabel('month', '2026-04-01', '2026-09-01')).toBe('2026-04 → 2026-09');
    expect(rangeLabel('month', '2026-04-01', '2026-04-01')).toBe('2026-04');
    expect(rangeLabel('week', '2025-12-29', '2026-01-05')).toBe('2026-W01 → 2026-W02');
  });
});
