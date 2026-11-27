// Captures full-page screenshots of a local BookStack instance with headless Chrome, over the
// DevTools protocol, with no dependencies (Node 22+ has fetch and WebSocket built in).
//
//   BS_EMAIL=... BS_PASSWORD=... [BS_TOUCH=1] node capture.mjs <urls.json> <outDir> [viewportHeight]
//
// The viewport is 1920 CSS pixels wide at device scale 2, which gives the 3840-pixel width of
// ARC-Bench's BookStack screenshots. The login page is captured logged out; the rest after login.
// BS_TOUCH=1 reports a touch screen to the pages captured after login.
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const [urlsPath, outDir, vh = '1080'] = process.argv.slice(2);
const urls = JSON.parse(readFileSync(urlsPath, 'utf8'));
mkdirSync(outDir, { recursive: true });
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const profile = mkdtempSync(path.join(process.env.TMPDIR || tmpdir(), 'bs-cdp-'));
const port = 9333;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Refuse to attach to a browser left over from an earlier run.
try { await fetch(`http://127.0.0.1:${port}/json/version`); console.error(`port ${port} is already in use; close that browser first`); process.exit(1); } catch { /* free */ }

const proc = spawn(chrome, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--window-size=1920,1080', 'about:blank'], { stdio: 'ignore' });
let ws;
try {
  let targets = [];
  for (let i = 0; i < 100 && !targets.some((t) => t.type === 'page'); i++) {
    try { targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); } catch { await sleep(200); }
  }
  ws = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  let seq = 0;
  const pending = new Map();
  const listeners = new Set();
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } else if (m.method) { listeners.forEach((l) => l(m)); }
  });
  const send = (method, params = {}) => new Promise((res) => {
    const i = ++seq; pending.set(i, res); ws.send(JSON.stringify({ id: i, method, params }));
  }).then((m) => { if (m.error) throw new Error(`${method}: ${JSON.stringify(m.error)}`); return m.result; });
  const waitEvent = (name, ms = 30000) => new Promise((res, rej) => {
    const l = (m) => { if (m.method === name) { clearTimeout(t); listeners.delete(l); res(m.params); } };
    const t = setTimeout(() => { listeners.delete(l); rej(new Error(`timeout waiting for ${name}`)); }, ms);
    listeners.add(l);
  });

  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: Number(vh), deviceScaleFactor: 2, mobile: false });
  const go = async (url) => { const loaded = waitEvent('Page.loadEventFired'); await send('Page.navigate', { url }); await loaded; await sleep(2000); };
  const shot = async (name) => {
    const { cssContentSize } = await send('Page.getLayoutMetrics');
    const h = Math.ceil(cssContentSize.height);
    const { data } = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: 1920, height: h, scale: 1 } });
    writeFileSync(path.join(outDir, `${name}.png`), Buffer.from(data, 'base64'));
    console.log(`captured ${name} (1920 x ${h} CSS px)`);
  };

  const base = new URL(Object.values(urls)[0]).origin;
  await go(`${base}/login`);
  await shot('login');
  const loggedIn = waitEvent('Page.loadEventFired');
  const { result } = await send('Runtime.evaluate', { returnByValue: true, expression: `(() => { const f = document.querySelector('form#login-form');
    if (!f) return 'no login form';
    f.querySelector('#email').value = ${JSON.stringify(process.env.BS_EMAIL)}; f.querySelector('#password').value = ${JSON.stringify(process.env.BS_PASSWORD)};
    f.submit(); return 'submitted'; })()` });
  if (result.value !== 'submitted') throw new Error(`login: ${result.value}`);
  await loggedIn;
  await sleep(1000);

  if (process.env.BS_TOUCH === '1') await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 10 });
  // BS_UA overrides the user agent for the pages captured after login (TinyMCE reads it to detect tablets).
  if (process.env.BS_UA) await send('Emulation.setUserAgentOverride', { userAgent: process.env.BS_UA });
  // BS_COARSE=1 also reports a coarse primary pointer with no hover, as on a tablet or convertible.
  if (process.env.BS_COARSE === '1') {
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'pointer', value: 'coarse' }, { name: 'any-pointer', value: 'coarse' },
      { name: 'hover', value: 'none' }, { name: 'any-hover', value: 'none' }] });
  }
  // BS_REGIONS_JS: a script evaluated on each page after load; its result is saved as <name>.regions.json.
  const regionsJs = process.env.BS_REGIONS_JS ? readFileSync(process.env.BS_REGIONS_JS, 'utf8') : null;
  // Collapsible sections that ARC's annotator had opened before capturing
  const expand = { create_shelf: ['Cover image', 'Shelf Tags'] };
  for (const [name, url] of Object.entries(urls)) {
    await go(url);
    if (expand[name]) {
      await send('Runtime.evaluate', { expression: `(() => { const want = ${JSON.stringify(expand[name])};
        document.querySelectorAll('[refs="collapsible@trigger"], .collapse-title, summary').forEach((b) => { if (want.some((w) => b.textContent.replace(/\\s+/g, ' ').trim().includes(w))) b.click(); }); })()` });
      await sleep(800);
    }
    if (regionsJs) {
      const { result } = await send('Runtime.evaluate', { expression: regionsJs, returnByValue: true });
      writeFileSync(path.join(outDir, `${name}.regions.json`), JSON.stringify(result.value, null, 2));
    }
    await shot(name);
  }
} finally {
  try { ws?.close(); } catch { /* closed */ }
  proc.kill();
  await sleep(500);
  rmSync(profile, { recursive: true, force: true });
}
