#!/usr/bin/env python3
"""Build one proposal site: content.json + brand.json + seller.json -> <out>/index.html + <out>/assets/.

Usage:
  python3 build.py --content content.json --brand brand.json --seller seller.json --out site/
                   [--photos client-brand.json] [--draft]

  --brand   tokens, fonts and logo for the page (client brand by default, or the seller's brand.json)
  --photos  brand.json whose "photos" fill the image slots (default: --brand). In seller-brand mode
            pass the client's brand.json here so the page still shows the client's own photos.
  --draft   downgrade missing content images to warnings (never use for a deliverable)

Paths inside brand.json are relative to that file; image paths in content.json are relative to content.json.
Everything referenced is copied into <out>/assets, so <out> is the only folder that gets deployed.
The build FAILS (exit 1) on: em or en dashes, leftover placeholder text, unknown source keys, wrong step
counts, a draft letter not marked "Not sent"/"Unsent", contacts without the "not verified decision makers" caveat,
a missing or empty systems section, an invalid system status, any seller "never_recommend" term in the
content, empty alt text, missing files, or any unfilled template slot.
"""
import argparse, colorsys, html, json, os, re, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, '..', 'assets', 'template')
ERR, WARN = [], []

KIND = {  # kind -> (default label, css class, phosphor icon)
    'input': ('Input', 'in', 'ph-file-text'),
    'claude': ('Claude', 'cl', 'ph-asterisk'),
    'skill': ('Skill', 'sk', 'ph-puzzle-piece'),
    'review': ('Owner review', 'rv', 'ph-seal-check'),
    'team': ('Your team', 'tm', 'ph-users-three'),
    'output': ('Output', 'out', 'ph-check-circle'),
}
LEGEND = [('claude', 'cl', 'drafts'), ('skill', 'sk', 'packaged skill'), ('review', 'rv', 'reviews'), ('team', 'tm', '')]
SYS_STATUS = {'confirmed': 'Confirmed', 'public': 'Public source', 'not_established': 'Not yet established'}
DASH = re.compile('[\u2012\u2013\u2014\u2015]|&[mn]dash;|&#821[12];')
PLACEHOLDER = re.compile(r'\bTODO\b|\bTBD\b|\bTKTK\b|PLACEHOLDER|lorem ipsum|\{\{|\}\}|\bXXX\b|\[insert|\[client|\[company|<placeholder|CHANGEME', re.I)
SRC_TOKEN = re.compile(r'\{src:([\w-]+)\|([^}]+)\}')


# ---------------------------------------------------------------- colour helpers
def hx(c):
    c = c.strip().lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    return '#' + ''.join(f'{max(0, min(255, round(v))):02x}' for v in rgb)


def mix(a, b, t):
    """t=0 -> a, t=1 -> b"""
    A, B = hx(a), hx(b)
    return to_hex([A[i] + (B[i] - A[i]) * t for i in range(3)])


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hx(c)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def nudge(fg, bg, target=4.5):
    """Move fg toward black or white (whichever is away from bg) until it reaches target contrast."""
    toward = '#000000' if lum(bg) > 0.4 else '#ffffff'
    for i in range(0, 101, 2):
        c = mix(fg, toward, i / 100)
        if contrast(c, bg) >= target:
            return c
    return toward


def palette(brand):
    c = {k: v for k, v in (brand.get('colors') or {}).items() if v}
    if 'primary' not in c or 'accent' not in c:
        ERR.append('brand.json colors need at least "primary" and "accent"')
        c.setdefault('primary', '#334155'); c.setdefault('accent', '#b08a4a')
    p, a = c['primary'], c['accent']
    paper = c.get('paper', '#ffffff')
    light = lum(paper) > 0.4
    t = {'paper': paper}
    # neutrals carry only a hint of the primary, so a loud brand colour never tints body text
    darkest = min((p, a), key=lum)
    other = a if darkest == p else p
    if light:
        t['ink'] = c.get('ink') or nudge(mix('#1b1d21', p, 0.14), paper, 12)
        t['muted'] = c.get('muted') or nudge(mix('#5d636b', p, 0.12), paper, 5.2)
        t['mist'] = c.get('mist') or mix(p, paper, 0.95)
        t['line'] = c.get('line') or mix(mix(p, '#8a9096', 0.6), paper, 0.8)
        t['line-2'] = c.get('line_2') or mix(mix(p, '#8a9096', 0.6), paper, 0.7)
        t['letter'] = c.get('letter') or mix(p, paper, 0.97)
        # the dark section: the brand's own dark colour if it has one, else a deep, slightly muted primary
        t['dark'] = c.get('dark') or (mix(darkest, '#000000', 0.15) if lum(darkest) < 0.06 else mix(mix(p, '#4a4f55', 0.25), '#0b0c0d', 0.55))
    else:  # dark page (e.g. a seller brand whose site is dark)
        t['ink'] = c.get('ink') or mix(p, '#ffffff', 0.92)
        t['muted'] = c.get('muted') or nudge(mix(p, '#ffffff', 0.62), paper, 5.2)
        t['mist'] = c.get('mist') or mix(paper, '#ffffff', 0.05)
        t['line'] = c.get('line') or mix(paper, '#ffffff', 0.14)
        t['line-2'] = c.get('line_2') or mix(paper, '#ffffff', 0.22)
        t['letter'] = c.get('letter') or mix(paper, '#ffffff', 0.09)
        t['dark'] = c.get('dark') or mix(paper, '#000000', 0.35)
    t['primary'] = p
    t['primary-dk'] = c.get('primary_dark') or mix(p, '#000000', 0.2)
    t['primary-text'] = c.get('primary_text') or nudge(p, paper, 4.5)
    # white button text unless it is clearly unreadable (brands rarely ship dark text on their primary)
    t['on-primary'] = c.get('on_primary') or ('#ffffff' if contrast('#ffffff', p) >= 4.0 or contrast('#ffffff', p) >= contrast('#111111', p) else '#111111')
    t['accent'] = a
    t['accent-ink'] = c.get('accent_ink') or nudge(a, paper, 4.5)
    t['on-accent'] = '#ffffff' if contrast('#ffffff', a) >= contrast('#111111', a) else '#111111'
    d = t['dark']
    t['dark-2'] = c.get('dark_2') or mix(d, '#ffffff', 0.06)
    t['d-ink'] = c.get('dark_ink') or mix(d, '#ffffff', 0.93)
    t['d-soft'] = c.get('dark_soft') or nudge(mix(d, '#ffffff', 0.68), d, 6)
    t['d-line'] = 'color-mix(in srgb,var(--d-ink) 14%,transparent)'
    t['d-accent'] = c.get('dark_accent') or nudge(mix(other if darkest == a else a, '#ffffff', 0.3), d, 5.5)
    t['on-d-accent'] = d if contrast(d, t['d-accent']) >= 4.5 else '#111111'
    t['on-dark'] = '#ffffff'
    for k in ('primary', 'accent'):
        if contrast(t['on-' + k], t[k]) < 4.5:
            WARN.append(f'{k} {t[k]} gives only {contrast(t["on-" + k], t[k]):.1f}:1 with its text colour; large text only')
    return t


# ---------------------------------------------------------------- text helpers
E = lambda s: html.escape(str(s), quote=True)
CLS = lambda name, on: ' class="%s"' % name if on else ''


def walk_strings(obj, path=''):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if not str(k).startswith('_'):
                yield from walk_strings(v, f'{path}.{k}' if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f'{path}[{i}]')


class Ctx:
    def __init__(self, content, sources):
        self.c, self.sources = content, sources

    def rich(self, s):
        """Escape text, then expand {src:key|Label} into a source link."""
        out, last = [], 0
        for m in SRC_TOKEN.finditer(s):
            out.append(E(s[last:m.start()]))
            key, label = m.group(1), m.group(2)
            url = self.sources.get(key)
            if not url:
                ERR.append(f'unknown source key "{key}" in: {s[:60]}')
                url = '#'
            out.append(f'<a href="{E(url)}" target="_blank" rel="noopener">{E(label)}</a>')
            last = m.end()
        out.append(E(s[last:]))
        return ''.join(out)


# ---------------------------------------------------------------- assets
class Assets:
    def __init__(self, out):
        self.dir = os.path.join(out, 'assets')
        os.makedirs(self.dir, exist_ok=True)
        self.map = {}

    def add(self, src, base, sub='', required=True):
        p = src if os.path.isabs(src) else os.path.normpath(os.path.join(base, src))
        if not os.path.isfile(p):
            (ERR if required else WARN).append(f'missing file: {p}')
            return None
        if p in self.map:
            return self.map[p]
        name = os.path.basename(p)
        rel = os.path.join('assets', sub, name) if sub else os.path.join('assets', name)
        n = 1
        while rel in self.map.values():
            stem, ext = os.path.splitext(name)
            rel = os.path.join('assets', sub, f'{stem}-{n}{ext}'); n += 1
        os.makedirs(os.path.dirname(os.path.join(os.path.dirname(self.dir), rel)), exist_ok=True)
        shutil.copyfile(p, os.path.join(os.path.dirname(self.dir), rel))
        self.map[p] = rel
        return rel


def img_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        pass
    with open(path, 'rb') as f:
        head = f.read(65536)
    if head[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', head[16:24])
    if head[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(head) and head[i] == 0xFF:
            marker, seg = head[i + 1], struct.unpack('>H', head[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack('>HH', head[i + 5:i + 9])
                return (w, h)
            i += 2 + seg
    m = re.search(rb'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', head[:3000]) if path.endswith('.svg') else None
    return (round(float(m.group(1))), round(float(m.group(2)))) if m else (800, 600)


def img_tag(assets, out, spec, base, eager=False, cls=''):
    if not spec or not spec.get('src'):
        return None
    if not (spec.get('alt') or '').strip():
        ERR.append(f'empty alt text for image {spec.get("src")}')
    rel = assets.add(spec['src'], base, required=not ARGS.draft)
    if not rel:
        return None
    w, h = img_size(os.path.join(out, rel))
    load = ' fetchpriority="high"' if eager else ' loading="lazy"'
    pos = f' style="object-position:{E(spec["position"])}"' if spec.get('position') else ''
    return f'<img src="{rel}" alt="{E(spec.get("alt", ""))}" width="{w}" height="{h}"{load}{pos}{cls}>'


# ---------------------------------------------------------------- fragments
def people(ctx, b):
    rows = ''.join(f'<li><span class="pn">{E(r["name"])}</span><span class="pr">{ctx.rich(r.get("role", ""))}</span>'
                   f'<span class="pu">{ctx.rich(r.get("use", ""))}</span></li>' for r in b['rows'])
    note = f' <span>{E(b["note"])}</span>' if b.get('note') else ''
    return f'<h5>{E(b.get("heading", "People to route through"))}{note}</h5><ul class="people">{rows}</ul>'


def letter(ctx, b):
    if not re.search(r'\bnot sent\b|\bunsent\b', b.get('note', ''), re.I):
        ERR.append(f'draft letter "{b.get("subject")}" must carry a note saying it is unsent ("Not sent" or "Unsent draft")')
    paras = ''.join(f'<p>{ctx.rich(p)}</p>' for p in b['body'])
    return (f'<figure class="letter"><figcaption><span>Subject</span>{E(b["subject"])}</figcaption>{paras}'
            f'<p class="unsent"><i class="ph ph-paper-plane-tilt" aria-hidden="true"></i>{ctx.rich(b["note"])}</p></figure>')


def brief(ctx, b):
    items = ''.join(f'<div><dt>{E(i["label"])}</dt><dd{CLS("g", i.get("guard"))}>{ctx.rich(i["text"])}</dd></div>'
                    for i in b['items'])
    return f'<dl class="brief">{items}</dl>'


def packet(ctx, b, assets, out, base):
    imgs = ''.join(t for t in (img_tag(assets, out, i, base) for i in b.get('images', [])) if t)
    pages = ''.join(f'<li><b>{E(p["label"])}</b><span>{ctx.rich(p["text"])}</span></li>' for p in b['pages'])
    if not imgs:
        return f'<div class="packet packet-noimg"><ol class="pages">{pages}</ol></div>'
    return f'<div class="packet"><div class="bottles">{imgs}</div><ol class="pages">{pages}</ol></div>'


def check(ctx, b):
    cols = b.get('columns', ['Item', 'Source', 'Status'])
    head = ''.join(f'<th scope="col">{E(c)}</th>' for c in cols)
    tone = {'ok': 'st-ok', 'hold': 'st-hold', 'own': 'st-own'}
    rows = ''.join(f'<tr><td>{ctx.rich(r["field"])}</td><td>{ctx.rich(r["source"])}</td>'
                   f'<td><span class="{tone.get(r.get("tone"), "st-own")}">{E(r["status"])}</span></td></tr>' for r in b['rows'])
    note = f' <span>{E(b["note"])}</span>' if b.get('note') else ''
    return f'<table class="check"><caption>{E(b["caption"])}{note}</caption><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'


def timeline(ctx, b):
    items = ''.join(f'<li{CLS("now", i.get("now"))}><span class="d">{E(i["date"])}</span><span class="t">{ctx.rich(i["text"])}</span></li>'
                    for i in b['items'])
    return f'<ol class="timeline-mini">{items}</ol>'


def calc(ctx, b):
    cells = ''.join(f'<div{CLS("diff", x.get("diff"))}><span>{E(x["label"])}</span><b>{E(x["value"])}</b></div>' for x in b['cells'])
    note = f' <span>{E(b["note"])}</span>' if b.get('note') else ''
    if not b.get('note'):
        WARN.append(f'calc "{b.get("title")}" has no note; label illustrative or synthetic figures')
    q = f'<p class="calc-q"><b>{E(b.get("question_label", ""))}</b> {ctx.rich(b.get("question", ""))}</p>' if b.get('question') else ''
    return f'<div class="calc"><p class="calc-k">{E(b["title"])}{note}</p><div class="calc-grid">{cells}</div>{q}</div>'


def example(ctx, ex, assets, out, base):
    src = ''
    parts = [f'<div class="ex-head"><p class="ex-kicker">{E(ex.get("kicker", "Worked example"))}</p><h4>{E(ex["title"])}</h4>'
             f'<p class="ex-why">{ctx.rich(ex["why"])}</p></div>']
    for b in ex.get('blocks', []):
        t = b.get('type')
        if t == 'brief': parts.append(brief(ctx, b))
        elif t == 'people': parts.append(people(ctx, b))
        elif t == 'letter': parts.append(letter(ctx, b))
        elif t == 'packet': parts.append(packet(ctx, b, assets, out, base))
        elif t == 'check': parts.append(check(ctx, b))
        elif t == 'timeline': parts.append(timeline(ctx, b))
        elif t == 'calc': parts.append(calc(ctx, b))
        elif t == 'note': parts.append(f'<p class="ex-note">{ctx.rich(b["text"])}</p>')
        else: ERR.append(f'unknown example block type "{t}"')
    return ''.join(parts)


def flow(u, kinds):
    if len(u['steps']) != 6:
        ERR.append(f'unit "{u["key"]}" needs exactly 6 steps (has {len(u["steps"])}); the trellis animation is timed for six')
    lis = []
    for i, s in enumerate(u['steps']):
        k = s.get('kind')
        if k not in KIND:
            ERR.append(f'unit "{u["key"]}" step {i + 1}: unknown kind "{k}" (use {", ".join(KIND)})'); k = 'claude'
        label, cls, icon = kinds[k], KIND[k][1], KIND[k][2]
        chip = ''
        if k == 'skill':
            name = s.get('skill', '')
            if not re.match(r'^/[a-z0-9][a-z0-9:_-]*$', name):
                ERR.append(f'unit "{u["key"]}" step {i + 1}: skill steps need "skill": "/skill-name" (got "{name}")')
            chip = f'<code class="sk-name">{E(name)}</code>'
        lis.append(f'<li class="post {cls}" style="--i:{i}"><span class="ic"><i class="ph {icon}" aria-hidden="true"></i></span>'
                   f'<span class="k">{E(label)}</span><b>{E(s["title"])}</b><span class="s">{E(s["text"])}</span>{chip}</li>')
    return f'<ol class="trellis" aria-label="{E(u["flow"])}, six steps"><span class="wire" aria-hidden="true"><span class="grape"></span></span>{"".join(lis)}</ol>'


def library(u):
    return '<ul class="lib">' + ''.join(
        f'<li><h5>{E(c["title"])}</h5><p><span>In</span>{E(c["in"])}</p><p><span>Out</span>{E(c["out"])}</p><p class="g"><span>Rule</span>{E(c["rule"])}</p></li>'
        for c in u['library']) + '</ul>'


def font_faces(brand, assets, base):
    css, preload = [], []
    fam = {}
    for role in ('display', 'body'):
        f = (brand.get('fonts') or {}).get(role) or {}
        name = f.get('family')
        if not name:
            ERR.append(f'brand.json fonts.{role}.family missing'); continue
        fam[role] = f"'{name}'," + f.get('fallback', 'Georgia,serif' if role == 'display' else "system-ui,-apple-system,'Segoe UI',sans-serif")
        for key, path in (f.get('files') or {}).items():
            m = re.match(r'^(\d{3})-(normal|italic)$', key)
            if not m:
                ERR.append(f'font file key "{key}" must look like 400-normal'); continue
            rel = assets.add(path, base, 'fonts')
            if not rel:
                continue
            fmt = {'woff2': 'woff2', 'woff': 'woff', 'ttf': 'truetype', 'otf': 'opentype'}[rel.rsplit('.', 1)[1].lower()]
            css.append(f"@font-face{{font-family:'{name}';src:url({rel}) format('{fmt}');font-weight:{m.group(1)};font-style:{m.group(2)};font-display:swap}}")
            if key in (f.get('preload') or ['500-normal' if role == 'display' else '400-normal']):
                preload.append(f'<link rel="preload" href="{rel}" as="font" type="font/{"woff2" if fmt == "woff2" else fmt}" crossorigin>')
    return '\n'.join(css), preload, fam


# ---------------------------------------------------------------- main
def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument('--content', required=True); ap.add_argument('--brand', required=True)
    ap.add_argument('--seller', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--photos'); ap.add_argument('--draft', action='store_true')
    ARGS = ap.parse_args()
    content = json.load(open(ARGS.content)); brand = json.load(open(ARGS.brand)); seller = json.load(open(ARGS.seller))
    photos_brand = json.load(open(ARGS.photos)) if ARGS.photos else brand
    cbase, bbase = os.path.dirname(os.path.abspath(ARGS.content)), os.path.dirname(os.path.abspath(ARGS.brand))
    pbase = os.path.dirname(os.path.abspath(ARGS.photos)) if ARGS.photos else bbase
    out = os.path.abspath(ARGS.out)
    if os.path.isdir(os.path.join(out, 'assets')):
        shutil.rmtree(os.path.join(out, 'assets'))
    os.makedirs(out, exist_ok=True)
    assets = Assets(out)

    # ---- text rules over every string the page can show
    for label, obj in (('content', content), ('seller', seller)):
        for path, s in walk_strings(obj):
            if DASH.search(s):
                ERR.append(f'{label}.{path}: em or en dash not allowed: "{s[:70]}"')
            if PLACEHOLDER.search(s):
                ERR.append(f'{label}.{path}: placeholder text left in: "{s[:70]}"')
    banned = seller.get('never_recommend') or []
    for path, s in walk_strings(content):
        for term in banned:
            if re.search(r'(?<![\w-])' + re.escape(term) + r'(?![\w-])', s, re.I):
                ERR.append(f'content.{path}: mentions "{term}", which the seller never recommends to clients')

    C = content
    client = C['client']['name']
    sources = C.get('sources', {})
    ctx = Ctx(C, sources)
    cta = seller.get('cta') or {}
    if not cta.get('url') or not cta.get('label'):
        ERR.append('seller.json needs cta.label and cta.url (the one CTA intent on the page)')
    tokens = palette(brand)
    faces, preloads, fam = font_faces(brand, assets, bbase)

    # ---- logo and favicon
    logo_rel = assets.add(brand['logo'], bbase) if brand.get('logo') else None
    if not logo_rel:
        ERR.append('brand.json "logo" missing')
    lw, lh = img_size(os.path.join(out, logo_rel)) if logo_rel else (200, 60)
    logo_alt = E(brand.get('name') or client)
    logo = f'<img src="{logo_rel}" alt="{logo_alt}" width="{lw}" height="{lh}">' if logo_rel else E(client)
    mark_rel = assets.add(brand['mark'], bbase, required=False) if brand.get('mark') else None
    favicon = f'<link rel="icon" href="{mark_rel or logo_rel}">'

    # ---- photos
    P = photos_brand.get('photos') or {}
    def photo(role, **kw):
        t = img_tag(assets, out, P.get(role), pbase, **kw)
        if not t:
            ERR.append(f'photo role "{role}" missing in {"--photos" if ARGS.photos else "brand"}.json photos')
        return t or ''
    hero_img = photo('hero', eager=True)
    lead = P.get('lead') or P.get('context')
    lead_rel = assets.add(lead['src'], pbase) if lead else None

    tokens_css = ':root{color-scheme:' + ('light' if lum(tokens['paper']) > 0.4 else 'dark') + ';' + ''.join(f'--{k}:{v};' for k, v in tokens.items()) + \
        f"--font-display:{fam.get('display', 'serif')};--font-body:{fam.get('body', 'sans-serif')};--ease:cubic-bezier(.16,1,.3,1);" + \
        (f"--logo-filter:{brand['logo_filter']};" if brand.get('logo_filter') else '') + \
        (f"--lead-img:url({lead_rel});" if lead_rel else '') + '}'
    css = faces + '\n' + tokens_css + '\n' + open(os.path.join(TPL, 'style.css')).read()
    js = open(os.path.join(TPL, 'app.js')).read()
    if hero_img:
        hero_src = re.search(r'src="([^"]+)"', hero_img).group(1)
        preloads.append(f'<link rel="preload" href="{hero_src}" as="image">')

    # ---- sections
    S = {}
    S['meta_title'] = E(C['meta']['title']); S['meta_description'] = E(C['meta']['description'])
    S['theme_color'] = tokens['paper']; S['favicon'] = favicon; S['preloads'] = '\n'.join(preloads)
    S['css'] = css; S['js'] = js; S['client_name'] = E(client); S['logo'] = logo
    S['prepared'] = E(C['meta']['prepared'])
    S['nav_links'] = ''.join(f'<a href="{E(n["href"])}">{E(n["label"])}</a>' for n in C.get('nav', []))
    ext = ' target="_blank" rel="noopener"'
    cta_url = E(cta.get('url', '#'))
    S['cta_small'] = f'<a class="btn btn-sm" href="{cta_url}"{ext}>{E(cta.get("label", ""))}</a>'
    S['cta_big'] = f'<a class="btn" href="{cta_url}"{ext}>{E(cta.get("label", ""))}</a>'
    H = C['hero']
    S['hero_label'] = E(H.get('label') or f'Prepared for {client}')
    S['hero_title'] = E(H['title']); S['hero_title_em'] = E(H['title_em']); S['hero_lede'] = ctx.rich(H['lede'])
    btns = H.get('buttons', [])
    for b in btns:
        if not b['href'].startswith('#'):
            ERR.append(f'hero button "{b["label"]}" must be an in-page anchor; the only outbound action is the seller CTA')
    S['hero_buttons'] = ''.join(f'<a class="btn{" btn-ghost" if i else ""}" href="{E(b["href"])}">{E(b["label"])}</a>' for i, b in enumerate(btns))
    S['hero_img'] = hero_img

    pat = C['pattern']
    if len(pat['steps']) != 4:
        ERR.append(f'pattern needs exactly 4 steps (has {len(pat["steps"])})')
    S['pattern_title'] = E(pat['title'])
    S['pattern_steps'] = ''.join(f'<li{CLS("rv", s.get("review"))} style="--p:{i}"><span class="n">{i + 1}</span><b>{E(s["title"])}</b><span>{E(s["text"])}</span></li>'
                                 for i, s in enumerate(pat['steps']))

    cx = C['context']
    S['context_img'] = photo('context'); S['context_title'] = E(cx['title']); S['context_body'] = ctx.rich(cx['body'])
    S['context_portfolio'] = (f'<ul class="brands" aria-label="{E(cx.get("portfolio_label", "Portfolio"))}">' + ''.join(f'<li>{E(x)}</li>' for x in cx['portfolio']) + '</ul>') if cx.get('portfolio') else ''
    S['context_facts'] = ('<dl class="facts">' + ''.join(f'<div><dt>{E(f["value"])}</dt><dd>{E(f["label"])}</dd></div>' for f in cx['facts']) + '</dl>') if cx.get('facts') else ''
    S['context_source'] = f'<p class="fine">{ctx.rich(cx["source_note"])}</p>' if cx.get('source_note') else ''
    if cx.get('facts') and not cx.get('source_note'):
        ERR.append('context.facts need a context.source_note saying where the figures come from')

    units = C['workflows']['units']
    keys = [u['key'] for u in units]
    kinds = {k: v[0] for k, v in KIND.items()}
    kinds.update(C['workflows'].get('kind_labels') or {})

    A = C.get('accounts')
    if A and A.get('items'):
        cards = []
        for i, it in enumerate(A['items']):
            if it.get('tab') and it['tab'] not in keys:
                ERR.append(f'account "{it["name"]}" points at unknown tab "{it["tab"]}"')
            unit = next((u for u in units if u['key'] == it.get('tab')), None)
            go = it.get('go') or (f'Open the {unit["tab"].lower()} example' if unit else 'See the workflows')
            tag = f'<span class="acct-tag">{E(it["tag"])}</span>' if it.get('tag') else ''
            tab_attr = f' data-tab="{E(it["tab"])}"' if it.get('tab') else ''
            cards.append(f'<a class="acct{" acct-lead" if i == 0 else ""} reveal" href="#workflows"{tab_attr}>'
                         f'{tag}<h3>{E(it["name"])}</h3><p>{ctx.rich(it["summary"])}</p>'
                         f'<p class="q"><span>{E(it.get("question_label", "First question"))}</span>{E(it["question"])}</p>'
                         f'<span class="acct-go">{E(go)} <i class="ph ph-arrow-right" aria-hidden="true"></i></span></a>')
        if len(cards) != 3:
            WARN.append(f'accounts layout is designed for 3 cards (has {len(cards)})')
        S['accounts_title'] = E(A['title']); S['accounts_lede'] = ctx.rich(A['lede'])
        S['accounts_cards'] = ''.join(cards); S['accounts_fine'] = ctx.rich(A.get('fine', ''))
    else:
        S['__drop_accounts'] = True

    W = C['workflows']
    S['workflows_label'] = E(W['label']); S['workflows_title'] = E(W['title']); S['workflows_fine'] = ctx.rich(W.get('fine', ''))
    S['tabs'] = ''.join(f'<button role="tab" id="tab-{E(u["key"])}" aria-controls="panel-{E(u["key"])}" aria-selected="{"true" if n == 0 else "false"}" tabindex="{0 if n == 0 else -1}">{E(u["tab"])}</button>'
                        for n, u in enumerate(units))
    panels, used = [], set()
    for u in units:
        used.update(s.get('kind') for s in u['steps'])
        ex = example(ctx, u['example'], assets, out, cbase) if u.get('example') else ''
        lib = f'<aside class="library"><h4>{E(u.get("library_title") or "Also in the " + u["tab"].lower() + " library")}</h4>{library(u)}</aside>' if u.get('library') else ''
        panels.append(f'''
    <section class="panel" role="tabpanel" id="panel-{E(u['key'])}" aria-labelledby="tab-{E(u['key'])}" tabindex="0">
      <div class="panel-head"><h3>{E(u['title'])}</h3><p>{ctx.rich(u['standfirst'])}</p></div>
      <p class="flow-name">{E(u['flow'])}</p>
      {flow(u, kinds)}
      <div class="panel-body"><article class="example">{ex}</article>{lib}</div>
    </section>''')
    S['panels'] = ''.join(panels)
    leg = {'claude': kinds['claude'] + ' drafts', 'skill': 'Packaged skill does the work', 'review': 'Owner reviews', 'team': kinds['team']}
    leg.update(W.get('legend_labels') or {})
    S['legend'] = ''.join(f'<li><i class="sw {cls}"></i>{E(leg[k])}</li>' for k, cls, _ in LEGEND if k in used)

    PL = C.get('pilot')
    if PL:
        S['pilot_title'] = E(PL['title']); S['pilot_lede'] = ctx.rich(PL['lede'])
        S['pilot_weeks'] = ''.join(f'<li class="reveal" style="--d:{i}"><span class="wk">{E(w["label"])}</span><h3>{E(w["title"])}</h3><p>{ctx.rich(w["text"])}</p><p class="out">{E(w["out"])}</p></li>'
                                   for i, w in enumerate(PL['weeks']))
        S['accept_title'] = E(PL['accept_title'])
        S['accept_criteria'] = ''.join(f'<li>{ctx.rich(c["text"])}{("<small>%s</small>" % E(c["note"])) if c.get("note") else ""}</li>' for c in PL['criteria'])
        S['accept_img'] = photo('accept'); S['accept_caption'] = ctx.rich(PL.get('accept_caption', ''))
    else:
        S['__drop_pilot'] = True

    SY = C.get('systems')
    if not SY or not SY.get('items'):
        ERR.append('systems section is required: list every client system named in the sources (status confirmed/public/not_established)')
        SY = {'title': '', 'lede': '', 'items': []}
    rows = []
    for it in SY['items']:
        st = it.get('status')
        if st not in SYS_STATUS:
            ERR.append(f'system "{it.get("name")}" status must be one of {", ".join(SYS_STATUS)}')
            st = 'not_established'
        rows.append(f'<div class="sys-{st}"><dt>{E(it["name"])} <span class="sys-st">{E(SYS_STATUS[st])}</span></dt><dd>{ctx.rich(it["text"])}</dd></div>')
    S['systems_title'] = E(SY.get('title', '')); S['systems_lede'] = ctx.rich(SY.get('lede', '')); S['systems_rows'] = ''.join(rows)

    R = C.get('ready')
    if R:
        S['ready_title'] = E(R['title']); S['ready_decisions'] = ''.join(f'<li>{ctx.rich(d)}</li>' for d in R['decisions'])
        S['setup_title'] = E(R.get('setup_title', '')); S['setup_rows'] = ''.join(f'<div><dt>{E(r["need"])}</dt><dd>{ctx.rich(r["answer"])}</dd></div>' for r in R.get('setup', []))
    else:
        S['__drop_ready'] = True
    S['close_title'] = E(C['close']['title']); S['close_body'] = ctx.rich(C['close']['body']); S['close_img'] = photo('close')
    S['footer_logo'] = f'<img src="{logo_rel}" alt="{logo_alt}" width="{lw}" height="{lh}" loading="lazy">' if logo_rel else ''
    sw = seller.get('website')
    S['seller_credit'] = f'<a href="{E(sw)}" target="_blank" rel="noopener">{E(seller["company"])}</a>' if sw else E(seller.get('company', ''))
    S['footer_note'] = ctx.rich(C.get('footer', {}).get('note', ''))

    # ---- contact caveat
    has_people = any(b.get('type') == 'people' for u in units for b in (u.get('example') or {}).get('blocks', []))
    if has_people and 'not verified decision makers' not in json.dumps(C, ensure_ascii=False).lower():
        ERR.append('pages that name contacts must say they are "relevant people, not verified decision makers" (usually in accounts.fine)')

    # ---- fill template
    page = open(os.path.join(TPL, 'page.html')).read()
    for sec in ('accounts', 'pilot', 'ready'):
        if S.pop(f'__drop_{sec}', False):
            page = re.sub(rf'<!--{sec}-->.*?<!--/{sec}-->', '', page, flags=re.S)
            S['nav_links'] = re.sub(rf'<a href="#{sec}">[^<]*</a>', '', S['nav_links'])
    page = re.sub(r'<!--/?(accounts|pilot|ready)-->\n?', '', page)
    def fill(m):
        k = m.group(1)
        if k not in S:
            ERR.append(f'template slot {{{{{k}}}}} has no value'); return ''
        return S[k]
    page = re.sub(r'\{\{(\w+)\}\}', fill, page)
    if '{{' in page:
        ERR.append('unfilled template slot left in output')
    for m in DASH.finditer(page):
        ERR.append(f'em or en dash in rendered page near: {page[max(0, m.start() - 40):m.end() + 20]!r}'); break

    for w in WARN:
        print('WARN ', w)
    if ERR:
        for e in ERR:
            print('ERROR', e)
        shutil.rmtree(assets.dir, ignore_errors=True)
        print(f'build FAILED with {len(ERR)} error(s); nothing written')
        sys.exit(1)
    open(os.path.join(out, 'index.html'), 'w').write(page)
    open(os.path.join(out, '.vercelignore'), 'w').write('*.json\n*.py\n*.cjs\n*.sh\n*.md\nshots/\n_src/\nintake/\n')
    print(f'wrote {os.path.join(out, "index.html")} ({len(page):,} bytes), {len(assets.map)} assets')


if __name__ == '__main__':
    main()
