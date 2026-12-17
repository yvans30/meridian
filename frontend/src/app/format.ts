export type Granularity = 'day' | 'week' | 'month' | 'quarter' | 'year';
export type Group = 'PERFORMANCE' | 'MARCHÉ' | 'MACRO · US' | 'AUTRES';
export type Intensity = 'none' | 'low' | 'medium' | 'strong';

const SIGNED = new Set(['return', 'spread']);
const GROUPS: Record<string, Group> = {
  close: 'PERFORMANCE', return: 'PERFORMANCE', spread: 'PERFORMANCE', volume: 'MARCHÉ',
  fed_funds: 'MACRO · US', us10y: 'MACRO · US', inflation: 'MACRO · US', unemployment: 'MACRO · US',
};
const UNITS: Record<string, string> = { usd: '$', percent: '%', points: 'pts', shares: 'M' };
const THRESHOLDS: Record<Granularity, [number, number]> = {
  day: [1.5, 4], week: [3, 8], month: [5, 15], quarter: [10, 30], year: [20, 80],
};

export function formatValue(key: string, unit: string, value: number | null): string {
  if (value === null) return '—';
  const scaled = unit === 'shares' ? value / 1_000_000 : value;
  const digits = unit === 'points' || unit === 'shares' ? 1 : 2;
  const text = Math.abs(scaled).toFixed(digits);
  if (Number(text) === 0) return text;
  if (scaled < 0) return `−${text}`;
  return SIGNED.has(key) ? `+${text}` : text;
}

export function unitLabel(unit: string): string {
  return UNITS[unit] ?? unit;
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
  return GROUPS[key] ?? 'AUTRES';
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
