#!/usr/bin/env node
// QA screenshots for a built proposal site.
// Usage: node shoot.cjs <siteDir | https://url> <shotsDir> [widths=1440,820,390]
// Serves <siteDir> on http://127.0.0.1:<random> (file:// blocks the self-hosted fonts), then for each width:
//   full-page screenshot (after scrolling so every .reveal has entered), and one screenshot of the
//   workflows section per tab. Prints JSON: console errors, page errors, failed requests (>=400),
//   horizontal overflow (with the widest offending elements), tab count, missing alt text.
// Exit code 1 when any error, failed request or overflow is found.
// Browser: CHROME=/path/to/chrome, else Playwright's cached chrome-headless-shell / Chromium.
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const http = require('node:http');

function loadPlaywright() {
  for (const mod of ['playwright', 'playwright-core']) { try { return require(mod); } catch (_) {} }
  const npx = path.join(os.homedir(), '.npm', '_npx');
  if (fs.existsSync(npx)) {
    for (const d of fs.readdirSync(npx)) for (const mod of ['playwright-core', 'playwright']) {
      const p = path.join(npx, d, 'node_modules', mod);
      if (fs.existsSync(p)) { try { return require(p); } catch (_) {} }
    }
  }
  console.error('Playwright not found. Run: npm i -g playwright-core && npx playwright install chromium-headless-shell');
  process.exit(2);
}

function findChrome() {
  if (process.env.CHROME && fs.existsSync(process.env.CHROME)) return process.env.CHROME;
  const roots = [path.join(os.homedir(), 'Library/Caches/ms-playwright'), path.join(os.homedir(), '.cache/ms-playwright')];
  const names = new Set(['chrome-headless-shell', 'headless_shell', 'Chromium', 'chrome']);
  const hits = [];
  const walk = (d, depth) => {
    if (depth > 6 || !fs.existsSync(d)) return;
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p, depth + 1); else if (names.has(e.name)) hits.push(p);
    }
  };
  roots.forEach(r => walk(r, 0));
  hits.sort((a, b) => (/headless/.test(b) - /headless/.test(a)) || b.localeCompare(a));
  return hits[0];
}

const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf', '.ico': 'image/x-icon' };
function serve(dir) {
  return new Promise(res => {
    const srv = http.createServer((req, rsp) => {
      let p = decodeURIComponent(req.url.split('?')[0]);
      if (p.endsWith('/')) p += 'index.html';
      let f = path.join(dir, p);
      try { if (fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); } catch (e) {}
      if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { rsp.writeHead(404); return rsp.end(); }
      rsp.writeHead(200, { 'Content-Type': TYPES[path.extname(f).toLowerCase()] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(rsp);
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

(async () => {
  const [target, outDir, widthsS = '1440,820,390'] = process.argv.slice(2);
  if (!target || !outDir) { console.error('Usage: node shoot.cjs <siteDir|url> <shotsDir> [widths]'); process.exit(1); }
  fs.mkdirSync(outDir, { recursive: true });
  let srv = null, base = target;
  if (!/^https?:/.test(target) && !fs.existsSync(path.join(target, 'index.html'))) { console.error('No index.html in ' + path.resolve(target)); process.exit(1); }
  if (!/^https?:/.test(target)) { srv = await serve(path.resolve(target)); base = `http://127.0.0.1:${srv.address().port}/`; }
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ executablePath: findChrome() });
  const report = { url: base, widths: {} };
  let bad = false;
  for (const w of widthsS.split(',').map(Number)) {
    const page = await browser.newPage({ viewport: { width: w, height: w < 600 ? 844 : 900 }, deviceScaleFactor: 1 });
    const r = { consoleErrors: [], pageErrors: [], failedRequests: [], overflow: null, tabs: 0, missingAlt: 0, shots: [] };
    // Third-party embeds (Google Docs memo previews) log their own errors inside their frames; only the page's own frames count.
    const own = f => { try { const u = f.url(); return !/^https:\/\/(docs|[a-z-]+\.clients6)\.google\.com\//.test(u); } catch (e) { return true; } };
    // Resource failures are judged by the response/requestfailed handlers below (own frames only), so skip the generic console line.
    page.on('console', m => { if (m.type() === 'error' && !/^Failed to load resource/.test(m.text())) r.consoleErrors.push(m.text()); });
    page.on('pageerror', e => r.pageErrors.push(String(e)));
    page.on('response', x => { if (x.status() >= 400 && own(x.frame())) r.failedRequests.push(`${x.status()} ${x.url()}`); });
    page.on('requestfailed', x => { if (own(x.frame())) r.failedRequests.push(`failed ${x.url()} ${x.failure() && x.failure().errorText}`); });
    await page.goto(base, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.evaluate(async () => {  // walk the page so every .reveal fires
      for (let y = 0; y < document.body.scrollHeight; y += Math.round(innerHeight * 0.6)) { scrollTo({ top: y, behavior: 'instant' }); await new Promise(z => setTimeout(z, 60)); }
      scrollTo({ top: 0, behavior: 'instant' });
    });
    await page.waitForTimeout(900);
    r.overflow = await page.evaluate(() => {
      const vw = document.documentElement.clientWidth, sw = document.documentElement.scrollWidth;
      const wide = [...document.querySelectorAll('body *')].filter(el => el.getBoundingClientRect().right > vw + 1 && getComputedStyle(el).position !== 'fixed')
        .slice(0, 8).map(el => `${el.tagName.toLowerCase()}.${[...el.classList].join('.')} right=${Math.round(el.getBoundingClientRect().right)}`);
      return { viewport: vw, scrollWidth: sw, overflowing: sw > vw, elements: sw > vw ? wide : [] };
    });
    r.missingAlt = await page.evaluate(() => [...document.images].filter(i => !i.hasAttribute('alt') || (!i.alt.trim() && !i.closest('[aria-hidden=true]'))).length);
    const f = path.join(outDir, `full-${w}.png`);
    await page.screenshot({ path: f, fullPage: true }); r.shots.push(f);
    const tabs = await page.$$('[role=tab]');
    r.tabs = tabs.length;
    for (let i = 0; i < tabs.length; i++) {
      await tabs[i].click();
      await page.waitForTimeout(650);
      const key = (await tabs[i].getAttribute('id')).slice(4);
      const s = path.join(outDir, `tab-${w}-${i + 1}-${key}.png`);
      await (await page.$('#workflows')).screenshot({ path: s }); r.shots.push(s);
    }
    if (r.consoleErrors.length || r.pageErrors.length || r.failedRequests.length || r.overflow.overflowing || r.missingAlt) bad = true;
    report.widths[w] = r;
    await page.close();
  }
  await browser.close();
  if (srv) srv.close();
  report.pass = !bad;
  console.log(JSON.stringify(report, null, 2));
  process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
