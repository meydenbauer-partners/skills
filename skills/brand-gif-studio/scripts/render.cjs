#!/usr/bin/env node
// Render a looping HTML animation to PNG frames by seeking every CSS and SVG (SMIL) animation.
// Usage: node render.cjs <page.html> <framesDir> [loopSeconds=6] [fps=15] [scale=2] [width=800] [height=1000]
// Browser: set CHROME=/path/to/chrome-or-headless-shell, or have Playwright's Chromium installed.
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');

function loadPlaywright() {
  for (const mod of ['playwright', 'playwright-core']) {
    try { return require(mod); } catch (_) {}
  }
  // Fall back to any npx cache copy (common after `npx playwright ...`).
  const npx = path.join(os.homedir(), '.npm', '_npx');
  if (fs.existsSync(npx)) {
    for (const d of fs.readdirSync(npx)) {
      for (const mod of ['playwright', 'playwright-core']) {
        const p = path.join(npx, d, 'node_modules', mod);
        if (fs.existsSync(p)) { try { return require(p); } catch (_) {} }
      }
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
      if (e.isDirectory()) walk(p, depth + 1);
      else if (names.has(e.name)) hits.push(p);
    }
  };
  roots.forEach(r => walk(r, 0));
  hits.sort().reverse();
  return hits[0]; // undefined lets Playwright use its own default
}

(async () => {
  const [page_, outDir, loopS = '6', fpsS = '15', scaleS = '2', wS = '800', hS = '1000'] = process.argv.slice(2);
  if (!page_ || !outDir) { console.error('Usage: node render.cjs <page.html> <framesDir> [loop] [fps] [scale] [w] [h]'); process.exit(1); }
  const loop = Number(loopS), fps = Number(fpsS), scale = Number(scaleS), width = Number(wS), height = Number(hS);
  fs.mkdirSync(outDir, { recursive: true });
  for (const f of fs.readdirSync(outDir)) if (/^f\d{4}\.png$/.test(f)) fs.unlinkSync(path.join(outDir, f));
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ executablePath: findChrome() });
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: scale });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto('file://' + path.resolve(page_));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  const n = Math.round(loop * fps);
  for (let f = 0; f < n; f++) {
    const t = f / fps;
    await page.evaluate(t => {
      for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; }
      for (const s of document.querySelectorAll('svg')) { if (s.pauseAnimations) { s.pauseAnimations(); s.setCurrentTime(t); } }
    }, t);
    await page.screenshot({ path: path.join(outDir, `f${String(f).padStart(4, '0')}.png`) });
  }
  const fonts = await page.evaluate(() => [...document.fonts].map(f => `${f.family} ${f.weight} ${f.style} ${f.status}`));
  const overflow = await page.evaluate(([w, h]) => {
    const out = [];
    for (const e of document.querySelectorAll('body *')) {
      const r = e.getBoundingClientRect();
      if (r.width && (r.right > w + 1 || r.bottom > h + 1) && getComputedStyle(e).position !== 'fixed') out.push(e.tagName + '.' + String(e.className).slice(0, 40));
    }
    return out.slice(0, 5);
  }, [width, height]);
  console.log(JSON.stringify({ frames: n, errors, fontsNotLoaded: fonts.filter(f => !f.endsWith('loaded')), offCanvas: overflow }));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
