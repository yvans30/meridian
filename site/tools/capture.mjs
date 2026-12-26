// Produces site/assets/img/{grid,period,known}-{dark,light}-{fr,en}.webp from the running application.
// Usage: node site/tools/capture.mjs   (app on APP_URL, default http://localhost:4200/; Brave or Chrome in BROWSER_BIN)
import { spawn } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const OUT = resolve(dirname(fileURLToPath(import.meta.url)), '../assets/img');
const BROWSER = process.env.BROWSER_BIN ?? '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const APP = process.env.APP_URL ?? 'http://localhost:4200/';
const TICKER = 'AAPL';
const KNOWN_ON = '2026-10-15';
const PORT = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function withBrowser(run) {
  const profile = mkdtempSync(join(tmpdir(), 'meridian-capture-'));
  const proc = spawn(BROWSER, ['--headless=new', '--disable-gpu', '--hide-scrollbars', `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${profile}`, '--no-first-run', 'about:blank'], { stdio: 'ignore' });
  try {
    let targets;
    for (let i = 0; i < 40 && !targets; i++) {
      try { targets = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); } catch { await sleep(250); }
    }
    const ws = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
    await new Promise((r) => (ws.onopen = r));
    let id = 0;
    const pending = new Map();
    ws.onmessage = (e) => { const m = JSON.parse(e.data); pending.get(m.id)?.(m); pending.delete(m.id); };
    const send = (method, params = {}) => new Promise((res, rej) => {
      const n = ++id;
      pending.set(n, (m) => (m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result)));
      ws.send(JSON.stringify({ id: n, method, params }));
    });
    const evaluate = async (expression) => {
      const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
      return r.result.value;
    };
    return await run({ send, evaluate });
  } finally { proc.kill(); }
}

async function open({ send, evaluate }, theme, lang) {
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 2, mobile: false });
  await send('Page.enable');
  await send('Page.navigate', { url: APP });
  await sleep(1500);
  await evaluate(`localStorage.setItem('meridian-theme', '${theme}'); localStorage.setItem('meridian-lang', '${lang}'); true`);
  await send('Page.navigate', { url: APP });
  await waitRows(evaluate);
  await evaluate(`(() => { const s = document.querySelector('select'); s.value = '${TICKER}';
    s.dispatchEvent(new Event('change', { bubbles: true })); return s.value; })()`);
  await sleep(1500);
  await waitRows(evaluate);
}

async function waitRows(evaluate) {
  for (let i = 0; i < 40; i++) {
    if ((await evaluate(`document.querySelectorAll('tr[data-row]').length`)) > 3) break;
    await sleep(500);
  }
  await sleep(600);
}

// Prices come from a provider whose redistribution terms are not checked: keep fundamentals and macro only.
const MASK = `(() => {
  for (const key of ['close', 'return', 'spread', 'volume']) document.querySelector('tr[data-row="' + key + '"]')?.remove();
  for (const row of document.querySelectorAll('tr[data-group]')) {
    if (/^(performance|march|market)/i.test(row.textContent.trim())) row.remove();
  }
  document.querySelector('[data-panel] dl')?.remove();
  return true;
})()`;

async function drag({ send, evaluate }, from, to) {
  const point = (i) => evaluate(`(() => { const r = document.querySelectorAll('th[data-period]')[${i}].getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; })()`);
  const a = await point(from);
  const b = await point(to);
  const mouse = (type, p, extra = {}) => send('Input.dispatchMouseEvent', { type, x: p.x, y: p.y, button: 'left', clickCount: 1, ...extra });
  await mouse('mouseMoved', a, { button: 'none' });
  await mouse('mousePressed', a, { buttons: 1 });
  for (let s = 1; s <= 8; s++) await mouse('mouseMoved', { x: a.x + ((b.x - a.x) * s) / 8, y: a.y }, { buttons: 1 });
  await mouse('mouseReleased', b);
  await mouse('mouseMoved', { x: 20, y: 890 }, { button: 'none' });
  await sleep(1200);
}

async function shot({ send, evaluate }, name) {
  await sleep(300);
  const height = await evaluate(`Math.ceil(Math.max(...['table', '[data-panel]'].map((s) => {
    const e = document.querySelector(s); return e ? e.getBoundingClientRect().bottom : 0; })) + 16)`);
  const r = await send('Page.captureScreenshot', { format: 'webp', quality: 86, clip: { x: 0, y: 0, width: 1440, height, scale: 1 } });
  writeFileSync(join(OUT, name), Buffer.from(r.data, 'base64'));
  console.log(name, `${Math.round((r.data.length * 3) / 4 / 1024)} Ko`, `1440×${height}`);
}

mkdirSync(OUT, { recursive: true });
await withBrowser(async (b) => {
  for (const theme of ['dark', 'light']) {
    for (const lang of ['fr', 'en']) {
      await open(b, theme, lang);
      await b.evaluate(MASK);
      await shot(b, `grid-${theme}-${lang}.webp`);

      await open(b, theme, lang);
      await drag(b, 5, 7);
      await b.evaluate(MASK);
      await shot(b, `period-${theme}-${lang}.webp`);

      await open(b, theme, lang);
      await b.evaluate(`(() => { const i = document.querySelector('input[data-as-of]'); i.value = '${KNOWN_ON}';
        i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); return i.value; })()`);
      await sleep(2000);
      await waitRows(b.evaluate);
      await b.evaluate(MASK);
      await shot(b, `known-${theme}-${lang}.webp`);
    }
  }
});
