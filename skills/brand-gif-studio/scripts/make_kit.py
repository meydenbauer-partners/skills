#!/usr/bin/env python3
"""Turn <kitDir>/brand.json into a self-contained brand kit the templates can use.

Usage: python3 make_kit.py <kitDir> [--no-fonts]

Writes:
  <kitDir>/kit.css      CSS variables (--bg --panel --card --card2 --line --line2 --ink --soft --muted
                        --teal --teal-hi --teal-deep --claude ...) plus shared classes. "teal" is the
                        historical name for the brand ACCENT; "claude" is the brand HIGHLIGHT.
  <kitDir>/fonts/       Google Fonts files for the display, body and mono families (offline: system fonts)
  <kitDir>/icons.js     tool logos + the client's own logo as data-mark="brand"
  <kitDir>/brand/       the client's logo (and optional mark)
Prints WCAG contrast ratios for the text colors and nudges derived ones until they pass AA (4.5).
Re-run it whenever brand.json changes; tool logos added with add_logo.py are kept.
"""
import base64, colorsys, json, os, re, shutil, subprocess, sys, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, '..', 'assets', 'kit')
UA_TTF = 'curl/8.0'  # a non-browser UA makes Google Fonts serve one full TTF per face (no unicode-range subsets)

# ---------- color helpers ----------
def hx(c):
    c = c.strip().lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    if not re.fullmatch(r'[0-9a-fA-F]{6}', c):
        raise ValueError(f'not a hex color: {c!r}')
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
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def nudge(fg, bg, target=4.5):
    """Move fg toward white (dark bg) or black (light bg) until it reaches target contrast."""
    if contrast(fg, bg) >= target:
        return fg
    toward = '#ffffff' if lum(bg) < 0.4 else '#000000'
    for i in range(1, 41):
        c = mix(fg, toward, i / 40)
        if contrast(c, bg) >= target:
            return c
    return toward

def rotate_hue(c, deg):
    r, g, b = [v / 255 for v in hx(c)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb((h + deg / 360) % 1, l, max(s, 0.45))
    return to_hex([r * 255, g * 255, b * 255])

def rgb_triplet(c):
    return ','.join(str(v) for v in hx(c))

# ---------- palette ----------
def palette(brand):
    c = {k: v for k, v in (brand.get('colors') or {}).items() if v}
    theme = (brand.get('theme') or 'dark').lower()
    accent = c.get('accent') or '#3b82f6'
    dark = theme != 'light'
    notes = []
    if dark:
        bg = c.get('bg') or mix(accent, '#000000', 0.9)
        if lum(bg) > 0.2:
            notes.append(f'theme is dark but bg {bg} is light; using a dark tint of the accent instead')
            bg = mix(accent, '#000000', 0.9)
        ink = c.get('ink') or mix('#ffffff', accent, 0.06)
    else:
        bg = c.get('bg') or '#ffffff'
        if lum(bg) < 0.5:
            notes.append(f'theme is light but bg {bg} is dark; using white instead')
            bg = '#ffffff'
        ink = c.get('ink') or mix('#0b1017', accent, 0.08)
    tint = mix(ink, accent, 0.35)
    p = {'bg': bg, 'ink': ink}
    if dark:
        p['panel'] = c.get('panel') or mix(bg, tint, 0.035)
        p['card'] = c.get('card') or mix(bg, tint, 0.055)
        p['card2'] = c.get('card2') or mix(bg, tint, 0.08)
        p['line'] = c.get('line') or mix(bg, tint, 0.13)
        p['line2'] = c.get('line2') or mix(bg, tint, 0.2)
        p['sunk'] = mix(bg, '#000000', 0.25)
    else:
        p['card'] = c.get('card') or mix(bg, '#ffffff', 0.8)
        p['panel'] = c.get('panel') or mix(bg, tint, 0.035)
        p['card2'] = c.get('card2') or mix(bg, tint, 0.07)
        p['line'] = c.get('line') or mix(bg, tint, 0.13)
        p['line2'] = c.get('line2') or mix(bg, tint, 0.21)
        p['sunk'] = mix(bg, tint, 0.05)
    p['soft'] = c.get('soft') or mix(ink, bg, 0.22)
    p['muted'] = c.get('muted') or mix(ink, bg, 0.42)
    # accent family ("teal" in the templates)
    if contrast(accent, bg) >= 4.5:
        p['teal-hi'] = accent
        p['teal'] = mix(accent, bg, 0.28) if dark else accent
    else:
        p['teal'] = accent
        p['teal-hi'] = nudge(accent, bg, 4.5)
    p['teal-deep'] = mix(bg, accent, 0.2 if dark else 0.12)
    p['accent2'] = c.get('accent2') or rotate_hue(accent, 40)
    hi = c.get('highlight') or c.get('accent2') or rotate_hue(accent, 160)
    p['claude'] = hi
    p['claude-hi'] = nudge(mix(hi, ink, 0.35), bg, 4.5)
    p['claude-deep'] = mix(bg, hi, 0.18 if dark else 0.1)
    p['warn'] = '#d9a441' if dark else '#a86b12'
    p['warn-deep'] = mix(bg, p['warn'], 0.3 if dark else 0.15)
    p['danger'] = '#e0455f'
    p['on-accent'] = '#000000' if min(contrast('#000000', p['teal']), contrast('#000000', p['teal-hi'])) >= \
        min(contrast('#ffffff', p['teal']), contrast('#ffffff', p['teal-hi'])) else '#ffffff'
    # text colors must pass AA on bg and on cards
    report = []
    for k in ('ink', 'soft', 'muted', 'teal-hi', 'claude-hi'):
        before = p[k]
        worst_bg = min((p['bg'], p['card'], p['panel']), key=lambda b: contrast(before, b))
        p[k] = nudge(before, worst_bg, 4.5)
        if p[k] != before:
            report.append(f'adjusted {k} {before} -> {p[k]} for contrast')
    return p, dark, notes + report

# ---------- fonts ----------
ROLES = {'display': [('normal', 500), ('italic', 400)], 'body': [('normal', 400), ('normal', 500), ('normal', 600)], 'mono': [('normal', 400)]}
ALIAS = {'display': 'BrandDisplay', 'body': 'BrandBody', 'mono': 'BrandMono'}
FALLBACK = {'display': "Georgia,'Times New Roman',serif", 'body': "'Helvetica Neue',Arial,sans-serif", 'mono': "Menlo,Consolas,monospace"}
LOCAL = {'display': ['Georgia', 'Times New Roman', 'DejaVu Serif', 'Liberation Serif'],
         'body': ['Helvetica Neue', 'Arial', 'Segoe UI', 'DejaVu Sans', 'Liberation Sans'],
         'mono': ['Menlo', 'Consolas', 'Courier New', 'DejaVu Sans Mono', 'Liberation Mono']}

def get(url, ua=UA_TTF, timeout=20):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': ua})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError:
        raise
    except Exception:  # curl fallback (macOS Python builds without CA certificates)
        out = subprocess.run(['curl', '-sfL', '--max-time', str(timeout), '-A', ua, url], capture_output=True)
        if out.returncode or not out.stdout:
            raise OSError(f'download failed: {url}')
        return out.stdout

def gf_face(family, style, weight):
    """Return (url, fmt) for one Google Fonts face, trying graceful fallbacks."""
    fam = urllib.parse.quote_plus(family)
    tries = [f'{fam}:ital,wght@{1 if style == "italic" else 0},{weight}', f'{fam}:wght@{weight}', fam]
    for q in tries:
        try:
            css = get(f'https://fonts.googleapis.com/css2?family={q}').decode()
        except Exception:
            continue
        blocks = re.findall(r'(/\*[^*]*\*/\s*)?@font-face\s*\{([^}]*)\}', css)
        # prefer a full face (no unicode-range), else the latin subset
        blocks.sort(key=lambda b: (0 if 'unicode-range' not in b[1] else 1 if 'latin */' in b[0] and 'ext' not in b[0] else 2))
        for _, body in blocks:
            m = re.search(r"url\((https://[^)]+)\)\s*format\('([a-z0-9]+)'\)", body)
            if m:
                return m.group(1), m.group(2), q != tries[0]
    return None

def build_fonts(kit, fonts, offline):
    os.makedirs(os.path.join(kit, 'fonts'), exist_ok=True)
    faces, credits, warns = [], [], []
    for role, wants in ROLES.items():
        family = (fonts or {}).get(role)
        got = 0
        for style, weight in wants:
            r = None if offline or not family else gf_face(family, style, weight)
            if r:
                url, fmt, approx = r
                ext = {'woff2': 'woff2', 'woff': 'woff'}.get(fmt, 'ttf')
                name = f'{role}-{style}-{weight}.{ext}'
                try:
                    open(os.path.join(kit, 'fonts', name), 'wb').write(get(url))
                except Exception:
                    r = None
            if r:
                faces.append(f"@font-face{{font-family:'{ALIAS[role]}';font-style:{style};font-weight:{weight};src:url(fonts/{name})}}")
                got += 1
                if approx:
                    warns.append(f'{family} has no {style} {weight}; used the closest available face')
            else:
                local = ','.join(f"local('{n}')" for n in LOCAL[role])
                faces.append(f"@font-face{{font-family:'{ALIAS[role]}';font-style:{style};font-weight:{weight};src:{local}}}")
        if family and got:
            credits.append(f'{ALIAS[role]} = {family} (Google Fonts, SIL OFL or Apache 2.0)')
        elif family:
            warns.append(f'WARNING: could not download "{family}" for {role} (offline or not a Google Font); using system fonts')
        else:
            warns.append(f'WARNING: no {role} font in brand.json; using system fonts')
    open(os.path.join(kit, 'fonts', 'FONTS.txt'), 'w').write('\n'.join(credits) + '\n')
    return '\n'.join(faces), credits, warns

# ---------- logos ----------
def data_uri(path):
    data = open(path, 'rb').read()
    head = data[:200].lstrip()
    if head.startswith(b'<svg') or head.startswith(b'<?xml'):
        mt = 'image/svg+xml'
    elif data[:3] == b'\xff\xd8\xff':
        mt = 'image/jpeg'
    elif data[:4] == b'\x00\x00\x01\x00':
        mt = 'image/x-icon'
    elif data[:4] == b'RIFF':
        mt = 'image/webp'
    else:
        mt = 'image/png'
    return f'data:{mt};base64,' + base64.b64encode(data).decode()

def place(kit, src, stem):
    """Copy a logo into kit/brand/<stem>.<ext>; return kit-relative path."""
    if not src:
        return None
    p = src if os.path.isabs(src) else os.path.join(kit, src)
    if not os.path.exists(p):
        print(f'WARNING: {stem} file not found: {src}')
        return None
    ext = os.path.splitext(p)[1].lower() or '.png'
    rel = f'brand/{stem}{ext}'
    dst = os.path.join(kit, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.abspath(p) != os.path.abspath(dst):
        for old in os.listdir(os.path.dirname(dst)):
            if old.startswith(stem + '.'):
                os.remove(os.path.join(os.path.dirname(dst), old))
        shutil.copy(p, dst)
    return rel

def embed_logos(kit, entries):
    js_path = os.path.join(kit, 'icons.js')
    s = open(js_path).read()
    m = re.search(r'window\.LOGOS=(\{.*?\});\n', s, re.S)
    logos = json.loads(m.group(1))
    for key in ('brand', 'brandmark'):
        logos.pop(key, None)
    for key, rel in entries.items():
        if rel:
            logos[key] = data_uri(os.path.join(kit, rel))
    open(js_path, 'w').write(s[:m.start(1)] + json.dumps(logos) + s[m.end(1):])

# ---------- css ----------
SHARED = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:800px;height:1000px;overflow:hidden;background:var(--bg)}
body{font-family:'BrandBody',var(--fb-body);color:var(--ink);position:relative;
 background:radial-gradient(620px 400px at 50% -4%,rgba(var(--teal-rgb),var(--glow-a)),transparent 70%),var(--bg)}
.mono{font-family:'BrandMono',var(--fb-mono);letter-spacing:.08em;text-transform:uppercase}
.serif{font-family:'BrandDisplay',var(--fb-display)}
.ico{display:inline-block;vertical-align:-2px;flex:none}
.mono-ico{display:inline-flex;align-items:center;justify-content:center;border-radius:4px;background:var(--teal-deep);color:var(--teal-hi);font-family:'BrandBody',var(--fb-body);font-weight:600;flex:none;line-height:1}
.pill{display:inline-flex;align-items:center;gap:5px;font-size:10px;font-weight:500;color:var(--ink);background:var(--card2);border:1px solid var(--line2);border-radius:999px;padding:3px 8px 3px 6px;white-space:nowrap}
.pill .ico,.pill .mono-ico{color:var(--teal-hi)}
.panel{border:1px solid var(--line);border-radius:14px;background:linear-gradient(180deg,var(--card),var(--panel))}
.tagline{font-family:'BrandDisplay',var(--fb-display);font-size:20px;color:var(--ink)}.tagline em{color:var(--teal-hi);font-style:italic}
.foot{position:absolute;left:32px;right:32px;bottom:24px;display:flex;justify-content:space-between;align-items:center}
.url{font-size:11px;color:var(--muted)}
.app{display:inline-flex;align-items:center;justify-content:center;background:#fff;overflow:hidden;flex:none;vertical-align:middle;box-shadow:0 0 0 1px rgba(var(--ink-rgb),.1),0 2px 6px rgba(0,0,0,var(--shadow-a))}
.app img{width:100%;height:100%;object-fit:contain;display:block}
/* client brand: logo lockup top-left, optional mark + url in the footer */
.brand{display:flex;align-items:center;gap:10px;height:32px}
.brand-logo{display:block;height:28px;width:auto;max-width:220px;object-fit:contain}
.brand.icon .brand-logo{width:28px;height:28px;border-radius:7px;background:#fff;box-shadow:0 0 0 1px rgba(var(--ink-rgb),.1)}
.brand-name{font-family:'BrandDisplay',var(--fb-display);font-weight:500;font-size:21px;line-height:1;color:var(--ink);white-space:nowrap}
.foot .sign{display:flex;align-items:center;gap:9px}
.foot .sign img{height:20px;display:block}
"""

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    kit = args[0]
    offline = '--no-fonts' in sys.argv
    bj = os.path.join(kit, 'brand.json')
    if not os.path.exists(bj):
        sys.exit(f'{bj} not found. Run brand_from_site.py <url> {kit}, or copy assets/brand.example.json there and edit it.')
    brand = json.load(open(bj))
    # base assets (keep a kit's icons.js so logos added with add_logo.py survive)
    os.makedirs(kit, exist_ok=True)
    if not os.path.exists(os.path.join(kit, 'icons.js')):
        shutil.copy(os.path.join(BASE, 'icons.js'), os.path.join(kit, 'icons.js'))
    if not os.path.exists(os.path.join(kit, 'logos')):
        shutil.copytree(os.path.join(BASE, 'logos'), os.path.join(kit, 'logos'))
    logo = place(kit, brand.get('logo'), 'logo')
    markp = place(kit, brand.get('mark'), 'mark')
    if not logo:
        print('WARNING: no logo; the brand name will show as text.')
    embed_logos(kit, {'brand': logo, 'brandmark': markp or logo})
    p, dark, notes = palette(brand)
    faces, credits, warns = build_fonts(kit, brand.get('fonts'), offline)
    vars_ = ';'.join(f'--{k}:{v}' for k, v in p.items())
    rgbs = ';'.join(f'--{k}-rgb:{rgb_triplet(v)}' for k, v in p.items())
    extra = (f"--glow-a:{.18 if dark else .10};--shadow-a:{.35 if dark else .12};--shadow-k:{1 if dark else .3};"
             f"--fb-display:{FALLBACK['display']};--fb-body:{FALLBACK['body']};--fb-mono:{FALLBACK['mono']};"
             f"--logo-filter:{'brightness(0) invert(1)' if brand.get('logo_invert') else 'none'}")
    css = (f"/* Brand GIF kit for {brand.get('name', 'brand')} ({'dark' if dark else 'light'} theme). Generated by make_kit.py from brand.json; edit brand.json, not this file. */\n"
           f"{faces}\n:root{{{vars_};\n{rgbs};\n{extra}}}\n" + SHARED +
           ".brand-logo{filter:var(--logo-filter)}\n")
    open(os.path.join(kit, 'kit.css'), 'w').write(css)
    print(f"kit written: {os.path.join(kit, 'kit.css')} ({'dark' if dark else 'light'} theme)")
    print(f"  accent {p['teal-hi']} (fills {p['teal']}), highlight {p['claude']}, bg {p['bg']}, ink {p['ink']}")
    for k in ('ink', 'soft', 'muted', 'teal-hi', 'claude-hi'):
        r = contrast(p[k], p['bg'])
        print(f"  contrast {k:9s}/bg {r:5.2f}:1 {'ok' if r >= 4.5 else 'WARNING under 4.5'}")
    for line in notes + warns:
        print('  ' + line)
    for line in credits:
        print('  font ' + line)
    print(f"  logo {logo or '(none)'}{', mark ' + markp if markp else ''}")


if __name__ == '__main__':
    main()
