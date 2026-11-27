#!/usr/bin/env bash
# Deploy a built proposal site to Vercel production, then verify it.
# ONLY run this when the user explicitly asked to deploy in this conversation. It publishes a public URL.
#
# Usage: bash deploy.sh <siteDir> <vercel-project-name> --scope <team-slug> --confirm-deploy
#   <siteDir>   the --out folder from build.py (index.html + assets/ only)
#   --scope     Vercel team slug (from seller.json deploy.scope); omit only for a personal account
# Checks after deploy: page 200, noindex present, every asset referenced by index.html returns 200,
# and content.json / brand.json / seller.json / build.py return 404. Prints the production URL last.
set -euo pipefail
SITE="${1:-}"; PROJECT="${2:-}"; shift 2 || true
SCOPE=""; CONFIRM=""
while [ $# -gt 0 ]; do
  case "$1" in
    --scope) SCOPE="$2"; shift 2;;
    --confirm-deploy) CONFIRM=1; shift;;
    *) echo "unknown argument: $1"; exit 2;;
  esac
done
if [ -z "$SITE" ] || [ -z "$PROJECT" ]; then sed -n '2,9p' "$0"; exit 2; fi
if [ -z "$CONFIRM" ]; then echo "Refusing: pass --confirm-deploy, and only after the user asked to deploy."; exit 2; fi
[ -f "$SITE/index.html" ] || { echo "No index.html in $SITE (run build.py first)"; exit 2; }
command -v vercel >/dev/null || { echo "Vercel CLI missing: npm i -g vercel, then vercel login"; exit 2; }
grep -q 'name="robots" content="noindex' "$SITE/index.html" || { echo "index.html lacks the noindex meta; rebuild"; exit 1; }
[ -f "$SITE/.vercelignore" ] || printf '*.json\n*.py\n*.cjs\n*.sh\n*.md\nshots/\n_src/\nintake/\n' > "$SITE/.vercelignore"
S=(); [ -n "$SCOPE" ] && S=(--scope "$SCOPE")

cd "$SITE"
vercel link --yes --project "$PROJECT" "${S[@]}"
OUT=$(vercel deploy --prod --yes "${S[@]}" 2>&1 | tee /dev/stderr)
URL=$(printf '%s\n' "$OUT" | grep -Eo 'https://[a-zA-Z0-9.-]+\.vercel\.app' | tail -1)
ALIAS="https://${PROJECT}.vercel.app"
for u in "$ALIAS" "$URL"; do code=$(curl -s -o /dev/null -w '%{http_code}' "$u/" || true); [ "$code" = 200 ] && { BASE="$u"; break; }; done
[ -n "${BASE:-}" ] || { echo "Deployed but the page does not answer 200 yet: $URL"; exit 1; }

fail=0
for a in $(grep -Eo '(src|href)="assets/[^"]+"' index.html | sed -E 's/^(src|href)="//; s/"$//' | sort -u); do
  c=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/$a"); [ "$c" = 200 ] || { echo "ASSET $c $a"; fail=1; }
done
for a in $(grep -Eo 'url\(assets/[^)]+\)' index.html | sed -E 's/^url\(//; s/\)$//' | sort -u); do
  c=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/$a"); [ "$c" = 200 ] || { echo "CSS ASSET $c $a"; fail=1; }
done
for f in content.json brand.json seller.json build.py; do
  c=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/$f"); [ "$c" = 404 ] || { echo "SHOULD BE 404: $f returned $c"; fail=1; }
done
curl -s "$BASE/" | grep -q 'noindex' || { echo "live page missing noindex"; fail=1; }
[ $fail = 0 ] && echo "checks passed" || echo "CHECKS FAILED"
echo "$BASE"
exit $fail
