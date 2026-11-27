#!/usr/bin/env bash
# Check the tools this skill needs and print the fix for anything missing.
ok=1
command -v node >/dev/null && echo "ok   node $(node -v)" || { echo "MISSING node: install Node.js 18+ (https://nodejs.org)"; ok=0; }
command -v ffmpeg >/dev/null && echo "ok   ffmpeg" || { echo "MISSING ffmpeg: brew install ffmpeg (macOS), apt install ffmpeg (Linux), winget install ffmpeg (Windows)"; ok=0; }
command -v python3 >/dev/null && echo "ok   python3" || { echo "MISSING python3: install Python 3.9+"; ok=0; }
command -v curl >/dev/null && echo "ok   curl" || echo "note curl missing: downloads use Python only (fine unless your Python lacks SSL certificates)"
if node -e "require('playwright')" 2>/dev/null || node -e "require('playwright-core')" 2>/dev/null || ls ~/.npm/_npx/*/node_modules/playwright-core >/dev/null 2>&1; then
  echo "ok   playwright"
else
  echo "MISSING playwright: npm i -g playwright-core"; ok=0
fi
if compgen -G "$HOME/Library/Caches/ms-playwright/chromium*" >/dev/null || compgen -G "$HOME/.cache/ms-playwright/chromium*" >/dev/null || [ -n "$CHROME" ]; then
  echo "ok   chromium"
else
  echo "MISSING chromium: npx playwright install chromium-headless-shell (or set CHROME=/path/to/chrome)"; ok=0
fi
python3 -c "import PIL" 2>/dev/null && echo "ok   pillow (optional: reads the logo's color)" || echo "note pillow not installed (optional): pip install pillow lets brand intake read the logo's color"
[ $ok = 1 ] && echo "All set." || exit 1
