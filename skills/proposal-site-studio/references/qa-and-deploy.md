# QA and deploy

## QA (every build)

1. `python3 scripts/build.py ...` exits 0. Read every WARN line.
2. `node scripts/shoot.cjs site/ shots/` exits 0. It serves over http://127.0.0.1 (file:// blocks fonts), scrolls so every reveal fires, and writes `full-<width>.png` plus `tab-<width>-<n>-<key>.png` for 1440, 820 and 390.
3. Look at the screenshots yourself (downscale or crop long pages). Check:
   - logo visible in nav and footer; fonts loaded (no Times fallback); photos match their alt text
   - trellis: six posts on one line at 1440, vertical at 390; skill steps show their `/name` chip
   - every tab: worked example, library, letter card legible; nothing clipped
   - no text over busy photo areas on the lead card; no orphan one-word lines in headings
   - systems section present with status chips
4. Read the page text once for dashes, unsupported claims, missing source links and anything a client would find presumptuous.
5. Report: commands, exit codes, the JSON summary (console errors, failed requests, overflow, missing alt per width) and what you looked at.

Browser: Playwright is loaded from local `node_modules`, then from any `~/.npm/_npx/*/node_modules/playwright-core`; Chromium from `CHROME=` or `~/Library/Caches/ms-playwright` (headless shell preferred). Install if missing: `npm i -g playwright-core && npx playwright install chromium-headless-shell`.

## Deploy (only after the user approves)

Ask first, in one line naming the folder, project name and team, and wait for a yes in this conversation. A request to build is not a request to deploy.

```
bash scripts/deploy.sh site/ <client-slug><project_suffix> --scope <seller.deploy.scope> --confirm-deploy
```

It runs `vercel link --yes --project <name> --scope <team>` then `vercel deploy --prod --yes --scope <team>` from `site/`, then checks: page 200, noindex present live, every `assets/...` reference 200, and `content.json`, `brand.json`, `seller.json`, `build.py` 404 (`site/` should not contain them; `.vercelignore` is a second guard). It prints the URL last. Redeploys reuse the same project name, so the URL stays stable.

Do not commit, push, or send the link to anyone unless asked. If the project should be private (password or Vercel protection), say so; the default is a public, unindexed URL.
