#!/usr/bin/env python3
"""Detect a client's brand from their public homepage and write <kitDir>/brand.json.

Usage: python3 brand_from_site.py <url> <kitDir> [--theme dark|light] [--force]

Fetches the homepage over plain HTTP (no browser), reads its CSS, and extracts:
  colors  CSS variables named primary/brand/accent, theme-color meta, most frequent non-gray colors,
           the page background (sets the theme), and the logo's dominant color if Pillow is installed
  fonts    Google Fonts links and font-family declarations; non-Google fonts map to a close Google font
  logo     apple-touch-icon, then og:image only if it looks like a logo, then a 128px favicon
  name     og:site_name / application-name / <title>
Prints what it found with a confidence for each item. If brand.json already exists it writes
brand.detected.json instead (use --force to overwrite). Then run: python3 make_kit.py <kitDir>
"""
import colorsys, json, os, re, subprocess, sys, urllib.parse, urllib.request
from collections import Counter
from html.parser import HTMLParser

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
GENERIC = {'sans-serif', 'serif', 'monospace', 'inherit', 'initial', 'unset', 'system-ui', '-apple-system', 'blinkmacsystemfont',
           'segoe ui', 'helvetica', 'helvetica neue', 'arial', 'ui-sans-serif', 'ui-serif', 'ui-monospace', 'apple color emoji',
           'segoe ui emoji', 'segoe ui symbol', 'noto color emoji', 'menlo', 'monaco', 'consolas', 'courier new', 'courier',
           'sfmono-regular', 'liberation mono', 'times new roman', 'times', 'georgia', 'cursive', 'emoji', 'math', 'fangsong',
           'icons', 'fontawesome', 'font awesome 5 free', 'font awesome 6 free', 'swiper-icons', 'dashicons', 'revicons', 'eicons'}
# Common commercial fonts -> close Google Fonts alternative
LOOKALIKE = {'sohne': 'Inter', 'söhne': 'Inter', 'graphik': 'Inter', 'gt america': 'Inter', 'sf pro': 'Inter', 'circular': 'DM Sans',
             'proxima nova': 'Montserrat', 'gotham': 'Montserrat', 'avenir': 'Nunito Sans', 'futura': 'Jost', 'brandon': 'Josefin Sans',
             'tiempos': 'Source Serif 4', 'gt sectra': 'Fraunces', 'canela': 'Cormorant Garamond', 'founders grotesk': 'Inter Tight',
             'aeonik': 'Manrope', 'satoshi': 'Manrope', 'general sans': 'Manrope', 'basis grotesque': 'DM Sans', 'apercu': 'DM Sans',
             'calibre': 'Inter', 'national': 'Inter', 'untitled sans': 'Inter', 'suisse': 'Inter', 'neue haas': 'Inter',
             'helvetica now': 'Inter', 'mabry': 'Space Grotesk', 'sohne mono': 'JetBrains Mono', 'söhne mono': 'JetBrains Mono'}


def fetch(url, limit=3_000_000, timeout=20):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(limit), r.geturl()
    except Exception:
        pass
    try:  # curl fallback (handles macOS Python builds without CA certificates)
        out = subprocess.run(['curl', '-sL', '--max-time', str(timeout), '-A', UA, '-w', '\n%{url_effective}', url],
                             capture_output=True, check=True).stdout
        body, _, final = out.rpartition(b'\n')
        return body[:limit], final.decode() or url
    except Exception:
        return None, url


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.styles, self.inline, self.title, self._in = [], {}, [], [], '', None

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or '') for k, v in attrs}
        if tag == 'link':
            self.links.append(a)
        elif tag == 'meta':
            k = (a.get('property') or a.get('name') or '').lower()
            if k and k not in self.metas:
                self.metas[k] = a.get('content', '')
        elif tag in ('style', 'title'):
            self._in = tag
        if a.get('style'):
            self.inline.append(a['style'])

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None

    def handle_data(self, d):
        if self._in == 'style':
            self.styles.append(d)
        elif self._in == 'title':
            self.title += d


# ---------- color helpers ----------
def norm_hex(c):
    c = c.lower().lstrip('#')
    if len(c) in (3, 4):
        c = ''.join(ch * 2 for ch in c[:3])
    return '#' + c[:6] if len(c) in (6, 8) else None


def rgb_to_hex(s):
    n = re.findall(r'[\d.]+%?', s)
    if len(n) < 3:
        return None
    vals = []
    for v in n[:3]:
        vals.append(float(v[:-1]) * 2.55 if v.endswith('%') else float(v))
    if len(n) >= 4 and float(n[3].rstrip('%')) < (50 if n[3].endswith('%') else 0.5):
        return None  # mostly transparent
    return '#' + ''.join(f'{max(0, min(255, round(v))):02x}' for v in vals)


def hls(c):
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hls(r, g, b)


def is_brandish(c):
    h, l, s = hls(c)
    return s >= 0.3 and 0.18 <= l <= 0.82


def hue_dist(a, b):
    d = abs(hls(a)[0] - hls(b)[0])
    return min(d, 1 - d) * 360


COLOR_RE = re.compile(r'#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)')


def colors_in(text):
    for m in COLOR_RE.finditer(text):
        v = m.group(0)
        c = norm_hex(v) if v.startswith('#') else rgb_to_hex(v)
        if c:
            yield c


def logo_color(path):
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        im = Image.open(path).convert('RGBA').resize((64, 64))
    except Exception:
        return None
    cnt = Counter()
    px = im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata()
    for r, g, b, a in px:
        if a < 128:
            continue
        c = '#%02x%02x%02x' % (r // 8 * 8, g // 8 * 8, b // 8 * 8)
        if is_brandish(c):
            cnt[c] += 1
    return cnt.most_common(1)[0][0] if cnt else None


def google_font_exists(name):
    data, _ = fetch('https://fonts.googleapis.com/css2?family=' + urllib.parse.quote_plus(name), limit=200_000, timeout=10)
    return bool(data) and b'@font-face' in data


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2:
        sys.exit(__doc__)
    url, kit = args
    if not url.startswith('http'):
        url = 'https://' + url
    theme_override = None
    if '--theme' in sys.argv:
        theme_override = sys.argv[sys.argv.index('--theme') + 1]
    os.makedirs(os.path.join(kit, 'brand'), exist_ok=True)
    html, final = fetch(url)
    if not html:
        sys.exit(f'Could not fetch {url}. Check the address, or write brand.json by hand (see references/brand-intake.md).')
    html = html.decode('utf-8', 'replace')
    page = Page()
    page.feed(html)
    base = final
    host = urllib.parse.urlparse(final).hostname or urllib.parse.urlparse(url).hostname
    domain = re.sub(r'^www\.', '', host or '')
    conf = {}

    # ---- CSS (inline + up to 6 linked stylesheets)
    css_parts = list(page.styles) + page.inline
    sheets = [urllib.parse.urljoin(base, l.get('href', '')) for l in page.links if 'stylesheet' in l.get('rel', '').lower() and l.get('href')]
    for s in sheets[:6]:
        data, _ = fetch(s, limit=1_500_000, timeout=15)
        if data:
            css_parts.append(data.decode('utf-8', 'replace'))
    css = '\n'.join(css_parts)

    # ---- colors
    var_cands = []
    for m in re.finditer(r'--([\w-]+)\s*:\s*([^;}{]+)', css):
        name, val = m.group(1).lower(), m.group(2)
        cs = list(colors_in(val))
        if not cs:
            continue
        score = 0
        for word, w in (('primary', 5), ('brand', 5), ('accent', 4), ('main', 2), ('highlight', 2), ('cta', 3), ('link', 1)):
            if word in name:
                score += w
        if score and is_brandish(cs[0]):
            var_cands.append((score, cs[0], name))
    freq = Counter(c for c in colors_in(css) if is_brandish(c))
    theme_color = norm_hex(page.metas.get('theme-color', '')) if page.metas.get('theme-color', '').startswith('#') else None
    bg = None
    for m in re.finditer(r'(?:^|[}\s,])(?:html|body|:root)\s*\{([^}]*)\}', css):
        mm = re.search(r'background(?:-color)?\s*:\s*([^;]+)', m.group(1))
        if mm:
            c = list(colors_in(mm.group(1)))
            if c:
                bg = c[0]
                break

    # ---- logo
    logo_src, logo_conf, logo_type = None, 'low', 'icon'
    touch = [l for l in page.links if 'apple-touch-icon' in l.get('rel', '').lower() and l.get('href')]
    if touch:
        touch.sort(key=lambda l: int((re.findall(r'\d+', l.get('sizes', '0')) or ['0'])[0]), reverse=True)
        logo_src, logo_conf = urllib.parse.urljoin(base, touch[0]['href']), 'high'
    og = page.metas.get('og:image', '')
    if not logo_src and og and re.search(r'logo|brand|icon', og, re.I):
        logo_src, logo_conf = urllib.parse.urljoin(base, og), 'medium'
    if not logo_src:
        logo_src, logo_conf = f'https://www.google.com/s2/favicons?domain={domain}&sz=128', 'medium'
    logo_path = None
    data, _ = fetch(logo_src, limit=5_000_000)
    if data and len(data) > 100:
        ext = '.svg' if data[:200].lstrip().startswith((b'<svg', b'<?xml')) else ('.jpg' if data[:3] == b'\xff\xd8\xff' else '.png')
        logo_path = f'brand/logo{ext}'
        open(os.path.join(kit, logo_path), 'wb').write(data)
    else:
        logo_conf = 'none'
    mark_path = None
    svg_icon = [l for l in page.links if 'icon' in l.get('rel', '').lower() and 'svg' in (l.get('type', '') + l.get('href', '')).lower()]
    if svg_icon:
        d2, _ = fetch(urllib.parse.urljoin(base, svg_icon[0]['href']), limit=500_000)
        if d2 and b'<svg' in d2[:2000]:
            mark_path = 'brand/mark.svg'
            open(os.path.join(kit, mark_path), 'wb').write(d2)
    lc = logo_color(os.path.join(kit, logo_path)) if logo_path and not logo_path.endswith('.svg') else None

    # ---- choose colors
    accent, accent_why = None, ''
    if var_cands:
        var_cands.sort(key=lambda x: (-x[0], -freq.get(x[1], 0)))
        accent, accent_why, conf['accent'] = var_cands[0][1], f'CSS variable --{var_cands[0][2]}', 'high'
    elif theme_color and is_brandish(theme_color):
        accent, accent_why, conf['accent'] = theme_color, 'theme-color meta tag', 'high'
    elif freq:
        accent, accent_why, conf['accent'] = freq.most_common(1)[0][0], 'most frequent color in the CSS', 'medium'
    elif lc:
        accent, accent_why, conf['accent'] = lc, 'dominant color of the logo', 'medium'
    else:
        accent, accent_why, conf['accent'] = '#3b82f6', 'nothing found; neutral blue default', 'low'
    if lc and conf['accent'] != 'high' and lc != accent and freq.get(lc, 0) == 0 and hue_dist(lc, accent) > 30:
        # logo color disagrees with a weak CSS guess: trust the logo
        accent, accent_why, conf['accent'] = lc, 'dominant color of the logo (CSS guess disagreed)', 'medium'
    others = [c for c, _ in freq.most_common(40) if hue_dist(c, accent) > 30]
    if lc and hue_dist(lc, accent) > 30 and lc not in others:
        others.insert(0, lc)
    accent2 = others[0] if others else None
    highlight = next((c for c in others[1:] if hue_dist(c, accent2) > 30), None) if accent2 else None
    if bg:
        theme = 'light' if hls(bg)[1] > 0.5 else 'dark'
        conf['theme'] = 'medium'
    else:
        theme, conf['theme'] = 'dark', 'low (default)'
    if theme_override in ('dark', 'light'):
        theme, conf['theme'] = theme_override, 'set by you'
    if bg and ((theme == 'dark') != (hls(bg)[1] <= 0.5)):
        bg = None  # site bg does not suit the chosen theme; let make_kit derive one

    # ---- fonts
    gf = []
    for l in page.links:
        h = l.get('href', '')
        if 'fonts.googleapis.com' in h:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(h).query)
            for fam in q.get('family', []):
                for f in fam.split('|'):
                    gf.append(f.split(':')[0].replace('+', ' ').strip())
    for m in re.finditer(r'@import\s+url\(["\']?(https://fonts\.googleapis\.com[^"\')]+)', css):
        for fam in urllib.parse.parse_qs(urllib.parse.urlparse(m.group(1)).query).get('family', []):
            gf.append(fam.split(':')[0].replace('+', ' ').strip())
    fam_count = Counter()
    head_fams = Counter()
    for m in re.finditer(r'([^{}]*)\{[^{}]*?font-family\s*:\s*([^;}]+)', css):
        sel, val = m.group(1), m.group(2)
        first = val.split(',')[0].strip().strip('"\'').strip()
        if not first or first.lower() in GENERIC or first.startswith('var('):
            continue
        fam_count[first] += 1
        if re.search(r'\bh1\b|\bh2\b|heading|display|title|hero', sel, re.I):
            head_fams[first] += 1
    for m in re.finditer(r'--[\w-]*(?:font-family|family|font-sans|font-serif|font-heading|font-body|font-display)[\w-]*\s*:\s*([^;}]+)', css):
        first = m.group(1).split(',')[0].strip().strip('"\'')
        if re.match(r'^[A-Za-z][\w \-]{1,40}$', first) and first.lower() not in GENERIC:
            fam_count[first] += 2

    checked = {}

    def resolve(name):
        if name in checked:
            return checked[name]
        clean = re.sub(r'[-_ ]?(var|variable|vf|web|webfont|regular|text|display)$', '', name, flags=re.I).strip()
        out = None
        for cand in dict.fromkeys((name, clean, re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', clean), clean.replace('-', ' ').title())):
            if cand and google_font_exists(cand):
                out = (cand, 'exact')
                break
        if not out:
            key = clean.lower().replace('-', ' ')
            for k, v in LOOKALIKE.items():
                if key.startswith(k):
                    out = (v, f'close match for {name}')
                    break
        checked[name] = out
        return out

    body = display = mono = None
    for name in gf + [n for n, _ in fam_count.most_common(10) if re.match(r'^[A-Za-z]', n)]:
        r = resolve(name)
        if not r:
            continue
        if re.search(r'mono|code', name, re.I) or re.search(r'mono|code', r[0], re.I):
            mono = mono or (r[0], r[1])
        elif not body:
            body = r
    for name, _ in head_fams.most_common(4):
        r = resolve(name)
        if r and not re.search(r'mono|code', r[0], re.I):
            display = r
            break
    conf['fonts'] = 'high' if body and body[1] == 'exact' else ('medium' if body else 'low')
    body = body or ('Inter', 'default')
    display = display or body
    mono = mono or ('JetBrains Mono', 'default')

    # ---- name and tagline
    title = re.sub(r'\s+', ' ', page.title).strip()
    parts = [p.strip() for p in re.split(r'\s[|\-\u2013\u2014:·]\s', title) if p.strip()]
    stem = re.sub(r'[^a-z0-9]', '', domain.split('.')[0].lower())
    name = page.metas.get('og:site_name') or page.metas.get('application-name') or page.metas.get('apple-mobile-web-app-title')
    if not name:
        name = next((p for p in parts if re.sub(r'[^a-z0-9]', '', p.lower()) == stem), None) or domain.split('.')[0].title()
    conf['name'] = 'high' if name and re.sub(r'[^a-z0-9]', '', name.lower()) == stem else 'medium'
    tag = next((p for p in parts if p != name and 2 <= len(p.split()) <= 8), '')
    tagline = (tag[0].upper() + tag[1:].lower().rstrip('.') + '.') if tag else ''

    brand = {
        'name': name.strip(),
        'url': f'https://{host}' if host else url,
        'logo': logo_path,
        'logo_type': logo_type,
        'logo_invert': False,
        'mark': mark_path,
        'theme': theme,
        'colors': {'bg': bg, 'panel': None, 'card': None, 'line': None, 'ink': None, 'soft': None, 'muted': None,
                   'accent': accent, 'accent2': accent2, 'highlight': highlight},
        'fonts': {'display': display[0], 'body': body[0], 'mono': mono[0]},
        'tagline': tagline,
        'banned_words': [],
        '_detected': {'source': final, 'confidence': conf, 'accent_from': accent_why,
                      'fonts_from': {'display': display[1], 'body': body[1], 'mono': mono[1]},
                      'logo_from': logo_src, 'logo_confidence': logo_conf},
    }
    out = os.path.join(kit, 'brand.json')
    if os.path.exists(out) and '--force' not in sys.argv:
        out = os.path.join(kit, 'brand.detected.json')
    json.dump(brand, open(out, 'w'), indent=2)

    print(f'Brand detected from {final}  ->  {out}')
    print(f"  name      {brand['name']}  ({conf['name']})")
    print(f"  accent    {accent}  ({conf['accent']}: {accent_why})")
    print(f"  accent2   {accent2 or '-'}   highlight {highlight or '- (derived)'}")
    print(f"  theme     {theme}  ({conf['theme']}){'  site bg ' + bg if bg else ''}")
    print(f"  fonts     display {display[0]} ({display[1]}), body {body[0]} ({body[1]}), mono {mono[0]} ({mono[1]})  [{conf['fonts']}]")
    print(f"  logo      {logo_path or 'none'}  ({logo_conf}: {logo_src}){'  mark ' + mark_path if mark_path else ''}")
    print(f"  tagline   {tagline or '-'}  (from the page title; confirm or clear)")
    print('Confirm with the user in one line (colors, logo, fonts), then: python3 make_kit.py ' + kit)


if __name__ == '__main__':
    main()
