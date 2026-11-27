#!/usr/bin/env python3
"""Brand intake: a public website -> <projectDir>/brand.json + assets (logo trimmed, photos resized, fonts self-hosted).

Usage:
  python3 intake.py <url> <projectDir> [--firecrawl branding.json] [--logo URL] [--primary #hex] [--accent #hex]
                    [--display "Family"] [--body "Family"] [--photo URL ...] [--max-photos 10] [--force]

What it does (plain HTTP, no browser):
  1. Reads the homepage and up to 6 stylesheets. If you saved a Firecrawl `branding` (and `images`) result as
     JSON, pass it with --firecrawl; its colours, fonts, logo and images take priority over the HTML guesses.
  2. Colours: primary = the darkest brand colour that carries white button text; accent = the most distinct
     other brand colour. Every other token is derived by build.py (pin any of them in brand.json afterwards).
  3. Fonts: maps the site's heading and body fonts to free @fontsource families (table FONT_MAP below; exact
     Google families are used as-is), checks them on api.fontsource.org, and downloads latin woff2 files from
     cdn.jsdelivr.net into assets/fonts/. Default pairing when nothing maps: Source Serif 4 + Hanken Grotesk.
  4. Logo: --logo, else Firecrawl logo, else an <img> whose src/alt/class says "logo" (header first), else the
     apple-touch-icon. Raster logos are trimmed with PIL getbbox; very light logos get logo_filter so they show
     on a white nav (check it). Favicon saved as the mark.
  5. Photos: large <img>/srcset/og:image/background images, downloaded, logos and icons skipped, resized to max
     1800 px wide (JPEG q82), assigned to roles hero/context/lead/accept/close by shape. Alt text comes from the
     site; any missing alt is written as "PLACEHOLDER: describe ..." so build.py refuses to ship it.
Writes brand.json (or brand.detected.json if brand.json exists, unless --force) and prints a confidence summary.
Confirm colours, logo, fonts and photo choices with the user before building.
"""
import colorsys, io, json, os, re, subprocess, sys, urllib.parse, urllib.request
from collections import Counter
from html.parser import HTMLParser

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
GENERIC = {'sans-serif', 'serif', 'monospace', 'inherit', 'initial', 'unset', 'system-ui', '-apple-system', 'blinkmacsystemfont',
           'segoe ui', 'helvetica', 'helvetica neue', 'arial', 'ui-sans-serif', 'ui-serif', 'ui-monospace', 'apple color emoji',
           'segoe ui emoji', 'segoe ui symbol', 'noto color emoji', 'menlo', 'monaco', 'consolas', 'courier new', 'courier',
           'sfmono-regular', 'liberation mono', 'times new roman', 'times', 'cursive', 'emoji', 'math', 'fangsong',
           'icons', 'fontawesome', 'font awesome 5 free', 'font awesome 6 free', 'swiper-icons', 'dashicons', 'revicons', 'eicons',
           'star', 'slick', 'icomoon', 'flexslider-icon'}
# Commercial or system font (prefix, lowercase) -> free @fontsource family. Serif first, then sans.
FONT_MAP = [
    ('adobe garamond', 'EB Garamond'), ('garamond', 'EB Garamond'), ('sabon', 'EB Garamond'), ('minion', 'Crimson Pro'),
    ('caslon', 'Libre Caslon Text'), ('baskerville', 'Libre Baskerville'), ('didot', 'Bodoni Moda'), ('bodoni', 'Bodoni Moda'),
    ('canela', 'Cormorant Garamond'), ('tiempos', 'Source Serif 4'), ('freight', 'Source Serif 4'), ('mercury', 'Source Serif 4'),
    ('chronicle', 'Source Serif 4'), ('georgia', 'Gelasio'), ('times', 'Tinos'), ('trajan', 'Cinzel'), ('gt sectra', 'Fraunces'),
    ('recoleta', 'Fraunces'), ('cooper', 'Fraunces'), ('ivar', 'Newsreader'), ('portrait', 'Newsreader'), ('domaine', 'Playfair Display'),
    ('helvetica now', 'Inter'), ('helvetica', 'Inter'), ('arial', 'Arimo'), ('sohne', 'Inter'), ('söhne', 'Inter'), ('graphik', 'Inter'),
    ('gt america', 'Inter'), ('sf pro', 'Inter'), ('circular', 'DM Sans'), ('proxima nova', 'Montserrat'), ('gotham', 'Montserrat'),
    ('avenir', 'Nunito Sans'), ('futura', 'Jost'), ('brandon', 'Josefin Sans'), ('gill sans', 'Lato'), ('founders grotesk', 'Inter Tight'),
    ('aeonik', 'Manrope'), ('satoshi', 'Manrope'), ('general sans', 'Manrope'), ('basis grotesque', 'DM Sans'), ('apercu', 'DM Sans'),
    ('calibre', 'Inter'), ('national', 'Inter'), ('untitled sans', 'Inter'), ('suisse', 'Inter'), ('neue haas', 'Inter'),
    ('mabry', 'Space Grotesk'), ('trade gothic', 'Archivo'), ('franklin gothic', 'Libre Franklin'), ('din', 'Barlow'),
    ('museo sans', 'Mulish'), ('acumin', 'Inter'), ('myriad', 'Source Sans 3'), ('open sans', 'Open Sans'),
]
DEFAULT = {'display': 'Source Serif 4', 'body': 'Hanken Grotesk'}
WANT = {'display': ['400-normal', '500-normal', '400-italic', '500-italic'], 'body': ['400-normal', '500-normal', '600-normal']}
# Framework default colours (Tailwind, Bootstrap) that show up in CSS without being the brand
FRAMEWORK = {'#3b82f6', '#2563eb', '#1d4ed8', '#60a5fa', '#ef4444', '#dc2626', '#10b981', '#22c55e', '#16a34a', '#6366f1', '#4f46e5',
             '#8b5cf6', '#a855f7', '#ec4899', '#f59e0b', '#eab308', '#f97316', '#14b8a6', '#06b6d4', '#0ea5e9', '#84cc16',
             '#0d6efd', '#6610f2', '#6f42c1', '#d63384', '#dc3545', '#fd7e14', '#ffc107', '#198754', '#20c997', '#0dcaf0', '#007bff', '#28a745', '#17a2b8'}
ROLES = ['hero', 'context', 'lead', 'accept', 'close']


def fetch(url, limit=8_000_000, timeout=25):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(limit), r.geturl()
    except Exception:
        pass
    try:
        out = subprocess.run(['curl', '-sfL', '--max-time', str(timeout), '-A', UA, '-w', '\n%{url_effective}', url],
                             capture_output=True, check=True).stdout
        body, _, final = out.rpartition(b'\n')
        return body[:limit], final.decode() or url
    except Exception:
        return None, url


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.metas, self.styles, self.inline, self.imgs, self.title = [], {}, [], [], [], ''
        self._in, self._depth_header = None, 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or '') for k, v in attrs}
        if tag in ('header', 'nav'):
            self._depth_header += 1
        if tag == 'link':
            self.links.append(a)
        elif tag == 'meta':
            k = (a.get('property') or a.get('name') or '').lower()
            if k and k not in self.metas:
                self.metas[k] = a.get('content', '')
        elif tag in ('style', 'title'):
            self._in = tag
        elif tag in ('img', 'source'):
            a['_in_header'] = self._depth_header > 0
            self.imgs.append(a)
        if a.get('style'):
            self.inline.append(a['style'])

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None
        if tag in ('header', 'nav') and self._depth_header:
            self._depth_header -= 1

    def handle_data(self, d):
        if self._in == 'style':
            self.styles.append(d)
        elif self._in == 'title':
            self.title += d


# ---------------- colour helpers
def norm_hex(c):
    c = c.lower().lstrip('#')
    if len(c) in (3, 4):
        c = ''.join(ch * 2 for ch in c[:3])
    return '#' + c[:6] if len(c) in (6, 8) else None


def rgb_to_hex(s):
    n = re.findall(r'[\d.]+%?', s)
    if len(n) < 3:
        return None
    vals = [float(v[:-1]) * 2.55 if v.endswith('%') else float(v) for v in n[:3]]
    if len(n) >= 4 and float(n[3].rstrip('%')) < (50 if n[3].endswith('%') else 0.5):
        return None
    return '#' + ''.join(f'{max(0, min(255, round(v))):02x}' for v in vals)


def hls(c):
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hls(r, g, b)


def lum(c):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def is_brandish(c):
    h, l, s = hls(c)
    return s >= 0.18 and 0.12 <= l <= 0.85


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


# ---------------- fonts
def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


FS_CACHE = {}


def fontsource(name):
    sid = slug(name)
    if sid not in FS_CACHE:
        FS_CACHE[sid] = None
        for u in (f'https://cdn.jsdelivr.net/npm/@fontsource/{sid}/metadata.json', f'https://api.fontsource.org/v1/fonts/{sid}'):
            data, _ = fetch(u, limit=400_000, timeout=12)
            try:
                meta = json.loads(data) if data else None
            except Exception:
                meta = None
            if isinstance(meta, dict) and meta.get('id') == sid:
                FS_CACHE[sid] = meta
                break
    return FS_CACHE[sid]


def map_font(name):
    """-> (fontsource meta, how) or (None, why)"""
    clean = re.sub(r'[-_ ]?(var|variable|vf|web|webfont|regular|text|display|pro|std|lt)$', '', name.strip(), flags=re.I).strip()
    for cand in dict.fromkeys((name, clean, re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', clean))):
        meta = fontsource(cand) if cand else None
        if meta:
            return meta, 'exact free family'
    key = clean.lower().replace('-', ' ')
    for k, v in FONT_MAP:
        if key.startswith(k) or k in key:
            meta = fontsource(v)
            if meta:
                return meta, f'free stand-in for {name}'
    if 'serif' in key and 'sans' not in key:
        return fontsource('Source Serif 4'), f'generic serif stand-in for custom {name}'
    if 'sans' in key or 'grotesk' in key or 'gothic' in key:
        return fontsource('Hanken Grotesk'), f'generic sans stand-in for custom {name}'
    return None, f'no free match for {name}'


def download_font(meta, key, fonts_dir):
    w, style = key.split('-')
    weights = meta.get('weights') or [400]
    if style not in (meta.get('styles') or ['normal']):
        return None
    wn = min(weights, key=lambda x: abs(x - int(w)))
    url = f'https://cdn.jsdelivr.net/npm/@fontsource/{meta["id"]}/files/{meta["id"]}-latin-{wn}-{style}.woff2'
    data, _ = fetch(url, limit=2_000_000, timeout=20)
    if not data or data[:4] != b'wOF2':
        return None
    fn = f'{meta["id"]}-{wn}-{style}.woff2'
    open(os.path.join(fonts_dir, fn), 'wb').write(data)
    return f'assets/fonts/{fn}'


# ---------------- images
def pil():
    try:
        from PIL import Image, ImageFile
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        return Image
    except ImportError:
        sys.exit('Pillow is required: python3 -m pip install Pillow')


def trim_logo(data, out_png):
    Image = pil()
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    alpha = im.getchannel('A')
    if alpha.getextrema()[0] < 250:  # has transparency: trim by alpha
        box = alpha.point(lambda v: 255 if v > 12 else 0).getbbox()
    else:  # opaque: trim the corner colour
        bg = Image.new('RGBA', im.size, im.getpixel((0, 0)))
        from PIL import ImageChops
        diff = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 18 else 0)
        box = diff.getbbox()
    if box:
        pad = 2
        box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
        im = im.crop(box)
    if im.width > 900:
        im = im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS)
    im.save(out_png, optimize=True)
    small = im.resize((48, 48))
    px = [p for p in (small.get_flattened_data() if hasattr(small, 'get_flattened_data') else small.getdata()) if p[3] > 128]
    light = bool(px) and sum((0.299 * r + 0.587 * g + 0.114 * b) for r, g, b, _ in px) / len(px) > 215
    return im.size, light


def best_src(a, base):
    cands = []
    for attr in ('srcset', 'data-srcset'):
        for part in (a.get(attr) or '').split(','):
            bits = part.strip().split()
            if bits:
                w = int(re.sub(r'\D', '', bits[1]) or 0) if len(bits) > 1 and bits[1].endswith('w') else 0
                cands.append((w, bits[0]))
    for attr in ('data-src', 'data-lazy-src', 'src'):
        if a.get(attr) and not a[attr].startswith('data:'):
            cands.append((0, a[attr]))
    if not cands:
        return None
    cands.sort(key=lambda x: -x[0])
    return urllib.parse.urljoin(base, cands[0][1].replace('&amp;', '&'))


def main():
    args, flags, multi = [], {}, {'--photo': []}
    it = iter(sys.argv[1:])
    for a in it:
        if a in ('--firecrawl', '--logo', '--primary', '--accent', '--display', '--body', '--max-photos'):
            flags[a] = next(it)
        elif a == '--photo':
            multi['--photo'].append(next(it))
        elif a.startswith('--'):
            flags[a] = True
        else:
            args.append(a)
    if len(args) != 2:
        sys.exit(__doc__)
    url, proj = args
    if not url.startswith('http'):
        url = 'https://' + url
    A = os.path.join(proj, 'assets')
    for d in ('fonts', 'photos'):
        os.makedirs(os.path.join(A, d), exist_ok=True)
    fc = json.load(open(flags['--firecrawl'])) if flags.get('--firecrawl') else {}
    fcb = fc.get('branding', fc) if isinstance(fc, dict) else {}
    raw, final = fetch(url)
    if not raw:
        sys.exit(f'Could not fetch {url}. Pass --firecrawl with a saved Firecrawl branding result, or write brand.json by hand.')
    page = Page()
    page.feed(raw.decode('utf-8', 'replace'))
    base = final
    host = urllib.parse.urlparse(final).hostname or ''
    conf, notes = {}, []

    css_parts = list(page.styles) + page.inline
    sheets = [urllib.parse.urljoin(base, l.get('href', '')) for l in page.links if 'stylesheet' in l.get('rel', '').lower() and l.get('href')]
    for s in sheets[:6]:
        data, _ = fetch(s, limit=2_000_000, timeout=15)
        if data:
            css_parts.append(data.decode('utf-8', 'replace'))
    css = '\n'.join(css_parts)

    # ---------------- colours
    fc_colors = {k: norm_hex(v) for k, v in ((fcb.get('colors') or {}).items()) if isinstance(v, str) and v.startswith('#')}
    freq = Counter(c for c in colors_in(css) if is_brandish(c) and c not in FRAMEWORK)
    var_c = Counter()
    for m in re.finditer(r'--([\w-]+)\s*:\s*([^;}{]+)', css):
        cs = [c for c in colors_in(m.group(2)) if is_brandish(c)]
        if cs and re.search(r'primary|brand|accent|main|highlight|cta|secondary', m.group(1), re.I):
            var_c[cs[0]] += 3
    theme = norm_hex(page.metas.get('theme-color', '')) if page.metas.get('theme-color', '').startswith('#') else None
    pool = Counter()
    for c, n in freq.most_common(30):
        pool[c] += n
    for c, n in var_c.items():
        pool[c] += n * 5
    if theme and is_brandish(theme):
        pool[theme] += 20
    for k in ('primary', 'accent', 'secondary'):
        if fc_colors.get(k) and is_brandish(fc_colors[k]):
            pool[fc_colors[k]] += {'primary': 200, 'accent': 120, 'secondary': 100}[k]
    for k in ('textPrimary', 'link', 'secondary'):
        v = fc_colors.get(k)
        if v and is_brandish(v):
            pool[v] += 60
    ranked = [c for c, _ in pool.most_common(25)]
    darkish = [c for c in ranked if contrast(c, '#ffffff') >= 4.5]
    primary = flags.get('--primary') or (fc_colors.get('primary') if fc_colors.get('primary') and contrast(fc_colors['primary'], '#ffffff') >= 3 else None) \
        or (darkish[0] if darkish else (ranked[0] if ranked else '#334155'))
    conf['primary'] = 'set by you' if flags.get('--primary') else ('firecrawl' if fc_colors.get('primary') == primary else ('css' if ranked else 'default'))
    rest = [c for c in ranked if hue_dist(c, primary) > 25 or abs(hls(c)[1] - hls(primary)[1]) > 0.25]
    accent = flags.get('--accent') or (fc_colors.get('accent') if fc_colors.get('accent') and fc_colors['accent'] != primary and is_brandish(fc_colors['accent']) and hls(fc_colors['accent'])[1] < 0.8 else None) \
        or next((c for c in rest[:5] if hls(c)[1] <= 0.75), rest[0] if rest else None)  # most frequent usable second colour
    if not accent:
        h, l, s = hls(primary)
        r, g, b = colorsys.hls_to_rgb((h + 0.08) % 1, min(0.62, l + 0.25), max(0.35, s))
        accent = '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))
        conf['accent'] = 'derived (no second brand colour found)'
    else:
        conf['accent'] = 'set by you' if flags.get('--accent') else 'detected'

    # ---------------- fonts
    fam_count, head_fams = Counter(), Counter()
    for l in page.links:
        h = l.get('href', '')
        if 'fonts.googleapis.com' in h:
            for fam in urllib.parse.parse_qs(urllib.parse.urlparse(h).query).get('family', []):
                for f in fam.split('|'):
                    fam_count[f.split(':')[0].replace('+', ' ').strip()] += 5
    for m in re.finditer(r'([^{}]*)\{[^{}]*?font-family\s*:\s*([^;}]+)', css):
        sel, val = m.group(1), m.group(2)
        first = val.split(',')[0].strip().strip('"\'').strip()
        if not first or first.lower() in GENERIC or first.startswith('var(') or not re.match(r'^[A-Za-z]', first):
            continue
        fam_count[first] += 1
        if re.search(r'\bh1\b|\bh2\b|heading|display|title|hero', sel, re.I):
            head_fams[first] += 1
    fc_fonts = []
    for f in (fcb.get('fonts') or []):
        n = f.get('family') if isinstance(f, dict) else f
        if n:
            fc_fonts.append(n)
    typo = (fcb.get('typography') or {}).get('fontFamilies') or {}
    stacks = (fcb.get('typography') or {}).get('fontStacks') or {}
    fc_head = (stacks.get('heading') or [None])[0] or typo.get('heading') or typo.get('display')
    fc_body = (stacks.get('paragraph') or [None])[0] or typo.get('primary') or typo.get('body')

    def pick(order, want_serif):
        for n in order:
            meta, how = map_font(n)
            if meta and ((meta.get('category') == 'serif') == want_serif or want_serif is None):
                return meta, f'{n} -> {meta["family"]} ({how})'
        return None, None

    head_order = [x for x in [flags.get('--display'), fc_head] if x] + [n for n, _ in head_fams.most_common(5)] + fc_fonts + [n for n, _ in fam_count.most_common(10)]
    body_order = [x for x in [flags.get('--body'), fc_body] if x] + fc_fonts + [n for n, _ in fam_count.most_common(10)]
    disp, disp_how = pick(head_order[:1], None) if flags.get('--display') else (None, None)
    if not disp:
        disp, disp_how = pick(head_order, True)  # brand serif first: the template is built around a display serif
    if not disp:
        disp, disp_how = pick(head_order, None)
    body, body_how = pick(body_order[:1], None) if flags.get('--body') else (None, None)
    if not body:
        body, body_how = pick([n for n in body_order if not disp or map_font(n)[0] != disp], False)
    if not disp:
        disp, disp_how = fontsource(DEFAULT['display']), f'default {DEFAULT["display"]} (no site font mapped)'
    if not body:
        body, body_how = fontsource(DEFAULT['body']), f'default {DEFAULT["body"]}'
    fonts = {}
    for role, meta, how in (('display', disp, disp_how), ('body', body, body_how)):
        files = {}
        for key in WANT[role]:
            p = download_font(meta, key, os.path.join(A, 'fonts')) if meta else None
            if p:
                files[key] = p
        fb = "Georgia,'Times New Roman',serif" if meta and meta.get('category') == 'serif' else "system-ui,-apple-system,'Segoe UI',sans-serif"
        fonts[role] = {'family': meta['family'] if meta else DEFAULT[role], 'fallback': fb, 'source': how, 'files': files}
        if not files:
            notes.append(f'WARNING: no font files downloaded for {role}; check network to cdn.jsdelivr.net')

    # ---------------- logo + mark
    logo_url = flags.get('--logo') or (fcb.get('images') or {}).get('logo') or fcb.get('logo')
    if isinstance(logo_url, dict):
        logo_url = logo_url.get('url') or logo_url.get('src')
    how = 'set by you' if flags.get('--logo') else ('firecrawl' if logo_url else '')
    inline_svg = None
    if not logo_url:
        cands = []
        for a in page.imgs:
            blob = ' '.join([a.get('src', ''), a.get('alt', ''), a.get('class', ''), a.get('id', '')]).lower()
            if 'logo' in blob:
                cands.append((0 if a.get('_in_header') else 1, best_src(a, base)))
        cands = [c for c in cands if c[1]]
        if cands:
            cands.sort(key=lambda x: x[0])
            logo_url, how = cands[0][1], 'img marked logo' + (' in header' if cands[0][0] == 0 else '')
    if not logo_url:  # inline <svg> logo in the header (common on modern sites)
        src = raw.decode('utf-8', 'replace')
        for m in re.finditer(r'<svg\b.*?</svg>', src, re.S | re.I):
            svg = m.group(0)
            ctx = src[max(0, m.start() - 300):m.start()].lower()
            if len(svg) > 600 and ('logo' in svg[:400].lower() or 'logo' in ctx[-200:]):
                svg = svg.replace('currentColor', primary)  # img-rendered SVG has no inherited colour
                if 'xmlns=' not in svg[:200]:
                    svg = svg.replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"', 1)
                logo_url, how, inline_svg = 'inline-svg', 'inline <svg> marked logo (currentColor set to primary; check)', svg.encode()
                break
    if not logo_url:
        touch = [l for l in page.links if 'apple-touch-icon' in l.get('rel', '').lower() and l.get('href')]
        if touch:
            logo_url, how = urllib.parse.urljoin(base, touch[0]['href']), 'apple-touch-icon (low: probably a square icon)'
    logo_rel, logo_filter = None, None
    if logo_url:
        data = inline_svg if logo_url == 'inline-svg' else fetch(logo_url, limit=6_000_000)[0]
        if data and data.lstrip()[:5] in (b'<svg ', b'<?xml') or (data and b'<svg' in data[:400]):
            logo_rel = 'assets/logo.svg'
            open(os.path.join(proj, logo_rel), 'wb').write(data)
            notes.append('logo is SVG: not trimmed; check its viewBox is tight and that it is dark enough for a white nav')
        elif data:
            try:
                size, light = trim_logo(data, os.path.join(proj, 'assets/logo.png'))
                logo_rel = 'assets/logo.png'
                if light:
                    logo_filter = 'brightness(0)'
                    notes.append('logo is very light (made for a dark header): logo_filter brightness(0) set; better: ask for a dark logo')
            except Exception as e:
                notes.append(f'logo download/trim failed: {e}')
    conf['logo'] = how or 'none found'
    mark_rel = None
    icons = [l for l in page.links if 'icon' in l.get('rel', '').lower() and l.get('href')]
    icons.sort(key=lambda l: ('apple' not in l.get('rel', ''), -int((re.findall(r'\d+', l.get('sizes', '0')) or ['0'])[0])))
    for l in icons[:3]:
        data, _ = fetch(urllib.parse.urljoin(base, l['href']), limit=1_000_000)
        if data and len(data) > 100:
            ext = '.svg' if b'<svg' in data[:400] else ('.ico' if data[:4] == b'\x00\x00\x01\x00' else '.png')
            mark_rel = f'assets/mark{ext}'
            open(os.path.join(proj, mark_rel), 'wb').write(data)
            break

    # ---------------- photos
    Image = pil()
    urls = list(multi['--photo'])
    for im in ((fcb.get('images') or {}).get('photos') or []) + (fc.get('images') or [] if isinstance(fc.get('images'), list) else []):
        if isinstance(im, str):
            urls.append(im)
    alts = {}
    for a in page.imgs:
        u = best_src(a, base)
        if u:
            urls.append(u)
            alts[u] = a.get('alt', '').strip()
    for m in re.finditer(r'background(?:-image)?\s*:[^;]*url\(["\']?([^"\')]+)', '\n'.join(page.inline + page.styles)):
        urls.append(urllib.parse.urljoin(base, m.group(1)))
    if page.metas.get('og:image'):
        urls.append(urllib.parse.urljoin(base, page.metas['og:image']))
    seen, paths, hashes, photos = set(), set(), [], []

    def ahash(img):
        g = img.convert('L').resize((12, 12))
        px = list(g.get_flattened_data() if hasattr(g, 'get_flattened_data') else g.getdata())
        avg = sum(px) / len(px)
        return [v > avg for v in px]
    maxn = int(flags.get('--max-photos', 10))
    for u in urls:
        if len(photos) >= maxn:
            break
        if u in seen or u == logo_url or re.search(r'logo|icon|sprite|favicon|badge|payment|\.svg(\?|$)|\.gif(\?|$)', u, re.I):
            continue
        seen.add(u)
        key = urllib.parse.urlparse(u).path  # same file served at several sizes or crops
        if key in paths:
            continue
        paths.add(key)
        data, _ = fetch(u, limit=15_000_000, timeout=20)
        if not data:
            continue
        try:
            im = Image.open(io.BytesIO(data))
            im.load()
        except Exception:
            continue
        w, h = im.size
        if w < 700 or h < 400 or not (0.45 <= w / h <= 3.2):
            continue
        if im.mode in ('RGBA', 'LA', 'P'):
            al = im.convert('RGBA').getchannel('A').resize((64, 64))
            px = list(al.get_flattened_data() if hasattr(al, 'get_flattened_data') else al.getdata())
            if sum(v < 200 for v in px) > len(px) * 0.08:
                continue  # cut-out product shot or graphic, not a photo
        im = im.convert('RGB')
        hsh = ahash(im)
        if any(sum(a != b for a, b in zip(hsh, h2)) < 18 for h2 in hashes):
            continue
        hashes.append(hsh)
        if w > 1800:
            im = im.resize((1800, round(h * 1800 / w)), Image.LANCZOS)
        fn = f'assets/photos/photo-{len(photos) + 1:02d}.jpg'
        im.save(os.path.join(proj, fn), 'JPEG', quality=82, optimize=True, progressive=True)
        alt = alts.get(u) or ''
        photos.append({'src': fn, 'alt': alt or f'PLACEHOLDER: describe {os.path.basename(fn)}', 'w': im.width, 'h': im.height, 'from': u})
    roles = {}
    if photos:
        by_area = sorted(photos, key=lambda p: -p['w'] * p['h'])
        wide = sorted(photos, key=lambda p: -p['w'] / p['h'])
        roles['hero'] = by_area[0]
        roles['close'] = next((p for p in wide if p is not roles['hero']), wide[0])
        rest = [p for p in by_area if p is not roles['hero'] and p is not roles['close']] or by_area
        for i, r in enumerate(('context', 'lead', 'accept')):
            roles[r] = rest[i % len(rest)]
        if len(photos) < 5:
            notes.append(f'only {len(photos)} usable photos: some roles repeat. Ask the client for more, or pass --photo URL')
    else:
        notes.append('no usable photos found (site may load images with JavaScript): pass --photo URL or a Firecrawl images result')
    brand = {
        'name': (page.metas.get('og:site_name') or re.split(r'\s[|\-:]\s', page.title.strip())[0] or host).strip(),
        'url': f'https://{host}',
        'logo': logo_rel, 'mark': mark_rel,
        'colors': {'primary': primary, 'accent': accent},
        'fonts': fonts,
        'photos': {r: {'src': p['src'], 'alt': p['alt']} for r, p in roles.items()},
        '_detected': {'source': final, 'confidence': conf, 'logo_from': logo_url, 'candidates': ranked[:8],
                      'all_photos': [{k: p[k] for k in ('src', 'alt', 'w', 'h', 'from')} for p in photos], 'notes': notes},
    }
    if logo_filter:
        brand['logo_filter'] = logo_filter
    out = os.path.join(proj, 'brand.json')
    if os.path.exists(out) and not flags.get('--force'):
        out = os.path.join(proj, 'brand.detected.json')
    json.dump(brand, open(out, 'w'), indent=2, ensure_ascii=False)
    print(f'Brand intake from {final} -> {out}')
    print(f'  name     {brand["name"]}')
    print(f'  primary  {primary} ({conf["primary"]})   accent {accent} ({conf["accent"]})   other candidates {", ".join(ranked[:6])}')
    print(f'  display  {fonts["display"]["family"]}: {fonts["display"]["source"]}  [{len(fonts["display"]["files"])} files]')
    print(f'  body     {fonts["body"]["family"]}: {fonts["body"]["source"]}  [{len(fonts["body"]["files"])} files]')
    print(f'  logo     {logo_rel or "none"} ({conf["logo"]}){"  filter " + logo_filter if logo_filter else ""}   mark {mark_rel or "none"}')
    print(f'  photos   {len(photos)} saved; roles ' + ', '.join(f'{r}={os.path.basename(p["src"])}' for r, p in roles.items()))
    for n in notes:
        print('  NOTE    ', n)
    print('Confirm colours, logo, fonts and photo roles with the user; replace any PLACEHOLDER alt text; then run build.py.')


if __name__ == '__main__':
    main()
