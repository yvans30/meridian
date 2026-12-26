import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = resolve(SITE, '..');
const PAGES = ['index.html', 'en/index.html'];
const REPO = 'https://github.com/yvans30/meridian';
const read = (path) => readFileSync(path, 'utf8');
const html = (page) => read(join(SITE, page));

test('both pages and the stylesheet exist', () => {
  for (const file of [...PAGES, 'assets/site.css']) assert.ok(existsSync(join(SITE, file)), file);
});

test('no script and no resource from another domain', () => {
  for (const page of PAGES) {
    const source = html(page);
    assert.doesNotMatch(source, /<script/i, `${page} has a script`);
    for (const [, url] of source.matchAll(/(?:src|href|srcset)="(https?:[^"]+)"/g)) {
      assert.ok(url === REPO || url.startsWith(REPO + '/'), `${page} links to ${url}`);
    }
    assert.doesNotMatch(source, /<link[^>]+rel="(?:stylesheet|preload|preconnect)"[^>]+href="https?:/i, page);
  }
  assert.doesNotMatch(read(join(SITE, 'assets/site.css')), /url\(\s*['"]?https?:/i);
});

test('every image has a non-empty alt and every local reference resolves', () => {
  for (const page of PAGES) {
    const source = html(page);
    for (const [tag] of source.matchAll(/<img\b[^>]*>/g)) {
      assert.match(tag, /\balt="[^"]+"/, `${page}: ${tag.slice(0, 80)}`);
    }
    const refs = [...source.matchAll(/(?:src|href)="([^"#]+)"/g)].map((m) => m[1]);
    const sets = [...source.matchAll(/srcset="([^"]+)"/g)].flatMap((m) => m[1].split(',').map((s) => s.trim().split(/\s+/)[0]));
    for (const ref of [...refs, ...sets]) {
      if (/^(https?:|mailto:)/.test(ref)) continue;
      const target = resolve(join(SITE, dirname(page)), ref.replace(/\/$/, '/index.html'));
      assert.ok(existsSync(target), `${page}: ${ref} not found`);
    }
  }
});

test('language pages reference each other', () => {
  assert.match(html('index.html'), /<html lang="fr"/);
  assert.match(html('en/index.html'), /<html lang="en"/);
  assert.match(html('index.html'), /rel="alternate"\s+hreflang="en"\s+href="en\/"/);
  assert.match(html('en/index.html'), /rel="alternate"\s+hreflang="fr"\s+href="\.\.\/"/);
});

test('the page keeps its promises: local only, source link, no application button', () => {
  assert.match(html('index.html'), /Pas de version en ligne/);
  assert.match(html('en/index.html'), /no online version/i);
  for (const page of PAGES) assert.ok(html(page).includes(REPO), page);
  for (const page of PAGES) assert.doesNotMatch(html(page), /Ouvrir l'application|Open the app/i, page);
});

function forbiddenWords() {
  const text = read(join(ROOT, 'docs/brand/voice.md'));
  const table = text.split('### Vocabulaire interdit')[1].split('###')[0];
  const rows = table.split('\n').filter((line) => line.startsWith('|')).slice(2);
  return rows.flatMap((row) => row.split('|')[2].split(/,|\s\/\s/)).map((w) => w.trim().toLowerCase()).filter(Boolean);
}

test('no forbidden vocabulary in the visible text or the alt texts', () => {
  const words = forbiddenWords();
  assert.ok(words.length > 30, 'forbidden list not parsed');
  for (const page of PAGES) {
    const source = html(page);
    const alts = [...source.matchAll(/\balt="([^"]*)"/g)].map((m) => m[1]).join(' ');
    const visible = source.replace(/<style[\s\S]*?<\/style>/g, ' ').replace(/<[^>]+>/g, ' ') + ' ' + alts;
    for (const word of words) {
      const pattern = new RegExp(`(^|[^\\p{L}])${word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}($|[^\\p{L}])`, 'iu');
      assert.doesNotMatch(visible, pattern, `${page}: forbidden word "${word}"`);
    }
  }
});

function block(css, open) {
  const start = css.indexOf(open);
  assert.ok(start >= 0, `block ${open} not found`);
  let depth = 0;
  for (let i = css.indexOf('{', start); i < css.length; i++) {
    if (css[i] === '{') depth++;
    if (css[i] === '}' && --depth === 0) return css.slice(css.indexOf('{', start) + 1, i);
  }
  throw new Error(`block ${open} not closed`);
}
const declarations = (css) => Object.fromEntries([...css.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]));
const marked = (css, name) => declarations(css.split(`/* tokens:${name}:start */`)[1].split(`/* tokens:${name}:end */`)[0]);

test('site tokens equal the application and brand tokens', () => {
  const site = read(join(SITE, 'assets/site.css'));
  const theme = read(join(ROOT, 'frontend/src/styles/theme.css'));
  const brand = read(join(ROOT, 'docs/brand/brand-tokens.css'));
  const source = {
    dark: { ...declarations(block(theme, ":root[data-theme='dark']")), ...declarations(block(brand, ":root[data-theme='dark']")), ...declarations(block(brand, ':root {')) },
    light: { ...declarations(block(theme, ":root[data-theme='light']")), ...declarations(block(brand, ":root[data-theme='light']")), ...declarations(block(brand, ':root {')) },
  };
  for (const name of ['dark', 'light']) {
    const tokens = marked(site, name);
    assert.ok(Object.keys(tokens).length >= 8, `${name}: tokens missing`);
    for (const [key, value] of Object.entries(tokens)) assert.equal(value, source[name][key], `${name} ${key}`);
  }
});

test('captures exist for every state, theme and language', () => {
  const files = existsSync(join(SITE, 'assets/img')) ? readdirSync(join(SITE, 'assets/img')) : [];
  for (const state of ['grid', 'period', 'known'])
    for (const theme of ['dark', 'light'])
      for (const lang of ['fr', 'en']) assert.ok(files.includes(`${state}-${theme}-${lang}.webp`), `${state}-${theme}-${lang}`);
});
