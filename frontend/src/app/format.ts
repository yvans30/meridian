import { CellMarkOut } from './api/types';
import { Lang, translate } from './i18n';

export type Granularity = 'day' | 'week' | 'month' | 'quarter' | 'year';
export type Group = 'performance' | 'market' | 'fundamentals' | 'macro' | 'other';
export type Intensity = 'none' | 'low' | 'medium' | 'strong';

const AMOUNTS = [
  'revenue', 'net_income', 'eps_diluted', 'operating_income', 'operating_cash_flow', 'capex', 'free_cash_flow',
];
const FUNDAMENTALS = [...AMOUNTS, ...AMOUNTS.flatMap((key) => [`${key}_yoy`, `${key}_ttm`]), 'operating_margin_ttm'];
const FUNDAMENTAL_KEYS = new Set(FUNDAMENTALS);
const SIGNED = new Set(['return', 'spread', ...AMOUNTS.map((key) => `${key}_yoy`)]);
const GROUPS: Record<string, Group> = {
  close: 'performance', return: 'performance', spread: 'performance', volume: 'market',
  fed_funds: 'macro', us10y: 'macro', inflation: 'macro', unemployment: 'macro',
  ...Object.fromEntries(FUNDAMENTALS.map((key) => [key, 'fundamentals' as Group])),
};
const UNITS: Record<string, string> = { usd: '$', percent: '%', points: 'pts', shares: 'M' };
const THRESHOLDS: Record<Granularity, [number, number]> = {
  day: [1.5, 4], week: [3, 8], month: [5, 15], quarter: [10, 30], year: [20, 80],
};

const SEPARATORS: Record<Lang, { decimal: string; thousands: string }> = {
  fr: { decimal: ',', thousands: '\u202f' }, en: { decimal: '.', thousands: ',' },
};

export function formatValue(key: string, unit: string, value: number | null, lang: Lang = 'fr'): string {
  if (value === null) return '—';
  const scaled = unit === 'shares' || unit === 'usd_total' ? value / 1_000_000 : value;
  const digits = unit === 'usd_total' ? 0 : unit === 'points' || unit === 'shares' ? 1 : 2;
  const fixed = Math.abs(scaled).toFixed(digits);
  const text = localized(fixed, unit === 'usd_total', lang);
  if (Number(fixed) === 0) return text;
  if (scaled < 0) return `−${text}`;
  return SIGNED.has(key) ? `+${text}` : text;
}

function localized(fixed: string, grouped: boolean, lang: Lang): string {
  const { decimal, thousands } = SEPARATORS[lang];
  const [whole, fraction] = fixed.split('.');
  const digits = grouped ? whole.replace(/\B(?=(\d{3})+(?!\d))/g, thousands) : whole;
  return fraction === undefined ? digits : `${digits}${decimal}${fraction}`;
}

export function markTitle(mark: CellMarkOut, until: string, lang: Lang = 'fr'): string {
  const days = Math.max(0, Math.round((Date.parse(until) - Date.parse(mark.published_at)) / 86_400_000));
  const one = new Intl.PluralRules(lang).select(days) === 'one';
  const age = translate(lang, one ? 'mark.dayAgo' : 'mark.daysAgo', { days });
  const filed = translate(lang, 'mark.filed', { date: mark.published_at });
  return `${mark.label ? `${mark.label} · ` : ''}${filed} (${age})`;
}

// In the yearly view a quarter is not the size of a column: the twelve-month rows take its place.
export function isDetail(key: string, granularity: Granularity = 'month'): boolean {
  if (!FUNDAMENTAL_KEYS.has(key)) return false;
  const twelveMonths = key.endsWith('_ttm');
  return granularity === 'year' ? !twelveMonths : twelveMonths || key.endsWith('_yoy');
}

export function coverage(
  mark: CellMarkOut | null | undefined, granularity: Granularity, lang: Lang = 'fr',
): string | null {
  if (!mark?.label) return null;
  if (granularity === 'quarter') return mark.label;
  return granularity === 'year' ? translate(lang, 'mark.asOfEnd', { label: mark.label }) : null;
}

export function unitLabel(unit: string, lang: Lang = 'fr'): string {
  return unit === 'usd_total' ? translate(lang, 'unit.usd_total') : (UNITS[unit] ?? unit);
}

export function periodLabel(granularity: Granularity, start: string): string {
  const [year, month] = start.split('-');
  switch (granularity) {
    case 'day': return start;
    case 'month': return `${year}-${month}`;
    case 'quarter': return `${year}-Q${Math.ceil(Number(month) / 3)}`;
    case 'year': return year;
    case 'week': {
      const [isoYear, week] = isoWeek(start);
      return `${isoYear}-W${String(week).padStart(2, '0')}`;
    }
  }
}

// The ISO year of a date is the year of the Thursday of its week.
function isoWeek(date: string): [number, number] {
  const day = new Date(`${date}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() + 4 - (day.getUTCDay() || 7));
  const yearStart = Date.UTC(day.getUTCFullYear(), 0, 1);
  return [day.getUTCFullYear(), Math.ceil(((day.getTime() - yearStart) / 86_400_000 + 1) / 7)];
}

export function groupOf(key: string): Group {
  return GROUPS[key] ?? 'other';
}

export function intensity(granularity: Granularity, value: number | null): Intensity {
  if (value === null) return 'none';
  const [first, second] = THRESHOLDS[granularity];
  const size = Math.abs(value);
  return size >= second ? 'strong' : size >= first ? 'medium' : 'low';
}

export function rangeLabel(granularity: Granularity, from: string, to: string): string {
  const first = periodLabel(granularity, from);
  return from === to ? first : `${first} → ${periodLabel(granularity, to)}`;
}
