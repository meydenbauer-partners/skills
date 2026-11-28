#!/usr/bin/env node
// Render one HTML post to a PNG at an exact size and report problems as JSON.
// Usage: node render_still.cjs <page.html> <out.png> <width> <height> [--safe story|feed|none]
// Also writes <out>-phone.png (390 px wide, what a phone shows) and, with --safe,
// <out>-safe.png with the platform UI zones shaded so a reviewer can see what gets covered.
// Exit code 1 when fonts failed to load, text overflows its box, an element leaves the canvas,
// or the page logged an error.
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');

function loadPlaywright() {
  const tries = ['playwright', 'playwright-core'];
  const roots = [process.env.NODE_PATH, '/usr/local/lib/node_modules', '/usr/local/lib/node_modules_global',
    path.join(os.homedir(), '.npm-global/lib/node_modules')].filter(Boolean);
  for (const m of tries) { try { return require(m); } catch (_) {} }
  for (const r of roots) for (const m of tries) { try { return require(path.join(r, m)); } catch (_) {} }
  console.error(JSON.stringify({ ok: false, error: 'Playwright not found. Install: npm i -g playwright && npx playwright install chromium' }));
  process.exit(2);
}

// Use CHROME if set, else any Chromium that Playwright or Puppeteer already downloaded.
function findChrome() {
  if (process.env.CHROME && fs.existsSync(process.env.CHROME)) return process.env.CHROME;
  const roots = ['ms-playwright', 'puppeteer'].flatMap(d => [path.join(os.homedir(), '.cache', d), path.join(os.homedir(), 'Library/Caches', d)]);
  if (process.env.PLAYWRIGHT_BROWSERS_PATH) roots.push(process.env.PLAYWRIGHT_BROWSERS_PATH);
  const names = new Set(['chrome-headless-shell', 'headless_shell', 'chrome', 'Chromium']);
  const hits = [];
  const walk = (d, depth) => {
    if (depth > 6 || !fs.existsSync(d)) return;
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) walk(p, depth + 1); else if (names.has(e.name)) hits.push(p);
    }
  };
  roots.forEach(r => walk(r, 0));
  return hits.sort().reverse()[0];
}

(async () => {
  const args = process.argv.slice(2);
  const [page_, out, wS, hS] = args;
  const safeIdx = args.indexOf('--safe');
  const safe = safeIdx > -1 ? args[safeIdx + 1] : 'none';
  if (!page_ || !out || !wS || !hS) {
    console.error('Usage: node render_still.cjs <page.html> <out.png> <width> <height> [--safe story|feed|none]');
    process.exit(1);
  }
  const width = Number(wS), height = Number(hS);
  const { chromium } = loadPlaywright();
  const exe = findChrome();
  const browser = await chromium.launch(exe ? { executablePath: exe } : {});
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('requestfailed', r => errors.push('failed to load ' + r.url()));
  await page.goto('file://' + path.resolve(page_));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(250);

  const report = await page.evaluate(({ width, height }) => {
    const fontsNotLoaded = [];
    document.fonts.forEach(f => { if (f.status === 'error') fontsNotLoaded.push(`${f.family} ${f.weight} ${f.style}`); });
    const used = new Set();
    document.querySelectorAll('body *').forEach(el => used.add(getComputedStyle(el).fontFamily.split(',')[0].replace(/["']/g, '').trim()));
    const overflow = [], offCanvas = [], slots = [];
    document.querySelectorAll('body *').forEach(el => {
      if (el.closest('[hidden]')) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const label = el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).split(' ')[0] : '');
      const cs = getComputedStyle(el);
      if (el.scrollWidth > el.clientWidth + 1 && cs.overflowX !== 'visible') overflow.push(label);
      else if (el.scrollHeight > el.clientHeight + 1 && cs.overflowY !== 'visible') overflow.push(label + ' (vertical)');
      if (r.left < -1 || r.top < -1 || r.right > width + 1 || r.bottom > height + 1) offCanvas.push(label);
      if (el.children.length === 0 && /\bSLOT\b/.test(el.textContent)) slots.push(label);
    });
    const dashes = /[\u2013\u2014]/.test(document.body.innerText);
    return { fontsNotLoaded, fontsUsed: [...used], overflow, offCanvas, unfilledSlots: slots, hasEmOrEnDash: dashes };
  }, { width, height });

  await page.screenshot({ path: out, clip: { x: 0, y: 0, width, height } });

  // Phone preview: the same pixels scaled to 390 px wide.
  const phone = out.replace(/\.png$/i, '') + '-phone.png';
  const pctx = await browser.newContext({ viewport: { width: 390, height: Math.round(height * 390 / width) } });
  const pp = await pctx.newPage();
  await pp.setContent(`<body style="margin:0"><img src="data:image/png;base64,${fs.readFileSync(out).toString('base64')}" style="width:390px;display:block"></body>`);
  await pp.screenshot({ path: phone });

  let safePath = null;
  if (safe !== 'none') {
    safePath = out.replace(/\.png$/i, '') + '-safe.png';
    const zones = safe === 'story'
      ? [[0, 0, width, 250], [0, height - 420, width, 420], [width - 140, 0, 140, height]]
      : [[0, 0, Math.round(width * 0.03), height], [width - Math.round(width * 0.03), 0, Math.round(width * 0.03), height]];
    await page.evaluate(zs => {
      for (const [x, y, w, h] of zs) {
        const d = document.createElement('div');
        Object.assign(d.style, { position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px',
          background: 'rgba(255,0,80,.28)', outline: '2px dashed rgba(255,0,80,.9)', zIndex: 9999 });
        document.body.appendChild(d);
      }
    }, zones);
    await page.screenshot({ path: safePath, clip: { x: 0, y: 0, width, height } });
  }
  await browser.close();

  const ok = !errors.length && !report.fontsNotLoaded.length && !report.overflow.length &&
    !report.offCanvas.length && !report.unfilledSlots.length && !report.hasEmOrEnDash;
  console.log(JSON.stringify({ ok, out, phone, safe: safePath, size: `${width}x${height}`, errors, ...report }, null, 2));
  process.exit(ok ? 0 : 1);
})();
