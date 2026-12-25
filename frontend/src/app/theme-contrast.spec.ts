import { readFileSync } from 'node:fs';

const css = readFileSync('src/styles/theme.css', 'utf8');

type Rgba = [number, number, number, number];

function tokens(theme: string): Record<string, string> {
  const block = new RegExp(`\\[data-theme='${theme}'\\]\\s*{([^}]*)}`).exec(css)?.[1] ?? '';
  const entries = [...block.matchAll(/--([\w-]+):\s*([^;]+);/g)].map(([, name, value]) => [name, value.trim()]);
  return Object.fromEntries(entries);
}

function parse(color: string): Rgba {
  const hex = /^#([0-9a-f]{6})$/i.exec(color);
  if (hex) return [0, 2, 4].map((i) => parseInt(hex[1].slice(i, i + 2), 16)).concat(1) as Rgba;
  const parts = /^rgba?\(([^)]+)\)$/.exec(color)?.[1].split(',').map(Number);
  if (!parts) throw new Error(`unreadable colour: ${color}`);
  return [parts[0], parts[1], parts[2], parts[3] ?? 1];
}

function blend(top: Rgba, bottom: Rgba): Rgba {
  const [r, g, b, a] = top;
  return [0, 1, 2].map((i) => [r, g, b][i] * a + bottom[i] * (1 - a)).concat(1) as Rgba;
}

function luminance([r, g, b]: Rgba): number {
  const [lr, lg, lb] = [r, g, b].map((v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lr + 0.7152 * lg + 0.0722 * lb;
}

function hue([r, g, b]: Rgba): number {
  const [max, min] = [Math.max(r, g, b), Math.min(r, g, b)];
  if (max === min) return 0;
  const d = max - min;
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return (h * 60 + 360) % 360;
}

function contrast(text: Rgba, background: Rgba): number {
  const [a, b] = [luminance(text), luminance(background)].sort((x, y) => y - x);
  return (a + 0.05) / (b + 0.05);
}

const PAIRS: [string, string][] = [
  ['ink', 'surface'], ['ink', 'panel'], ['muted', 'surface'], ['muted', 'panel'], ['up-ink', 'surface'],
  ['down-ink', 'surface'], ['warn-ink', 'warn-bg'], ['ink', 'heat-low-up'], ['ink', 'heat-low-down'],
  ['ink', 'select-bg'], ['up-ink', 'select-bg'], ['down-ink', 'select-bg'],
  ['ink', 'heat-mid-up'], ['ink', 'heat-mid-down'], ['on-strong', 'heat-strong-up'], ['on-strong', 'heat-strong-down'],
];

describe('theme contrast', () => {
  it.each(['dark', 'light'])('keeps every text and background pair readable in the %s theme', (theme) => {
    const palette = tokens(theme);
    const surface = parse(palette['surface']);
    for (const [text, background] of PAIRS) {
      const shown = blend(parse(palette[background]), surface);
      const ratio = contrast(blend(parse(palette[text]), shown), shown);
      expect(ratio, `${text} on ${background}`).toBeGreaterThanOrEqual(4.5);
    }
  });

  it.each(['dark', 'light'])('keeps the new-value mark visible against the cell in the %s theme', (theme) => {
    const palette = tokens(theme);
    const surface = parse(palette['surface']);
    expect(contrast(parse(palette['new-mark']), surface)).toBeGreaterThanOrEqual(3);
    expect(contrast(parse(palette['faint']), surface), 'faint').toBeGreaterThanOrEqual(3);
    expect(contrast(parse(palette['muted']), surface) - contrast(parse(palette['faint']), surface)).toBeGreaterThan(1);
  });

  it.each(['dark', 'light'])('keeps the warning hue at least 25 degrees from the fall hue in the %s theme', (theme) => {
    const palette = tokens(theme);
    const gap = Math.abs(hue(parse(palette['warn-ink'])) - hue(parse(palette['down-ink'])));
    expect(Math.min(gap, 360 - gap)).toBeGreaterThanOrEqual(25);
  });

  it.each(['dark', 'light'])('adds the brand tokens to the %s theme', (theme) => {
    expect(Object.keys(tokens(theme))).toEqual(
      expect.arrayContaining(['panel-raised', 'line-strong', 'focus-ring', 'shadow-pop']));
  });

  it('defines the same tokens in both themes', () => {
    expect(Object.keys(tokens('light')).sort()).toEqual(Object.keys(tokens('dark')).sort());
    expect(Object.keys(tokens('dark')).length).toBeGreaterThan(15);
  });
});
