#!/usr/bin/env python3
"""Start a new GIF from one of the five proven formats, in the client's brand.

Usage: python3 start.py <format> <workDir> <name> [--kit <kitDir>]
Formats: skills-grid, journey-route, isometric-stack, product-flow, record-router

Needs a built kit at <workDir>/kit (brand_from_site.py or a hand-written brand.json, then make_kit.py).
With --kit, copies that kit into <workDir>/kit first (useful for a second project in the same brand).
Creates <workDir>/<name>.html from the template with the brand name, logo lockup, tagline, url and call to action
filled in. Every other visible string is SAMPLE COPY: rewrite it for the user's prompt, then delete
the SAMPLE-COPY marker comment (package.py refuses to finish while it remains).
"""
import html, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, '..', 'assets', 'templates')
FORMATS = ['skills-grid', 'journey-route', 'isometric-stack', 'product-flow', 'record-router']


def tagline_html(t):
    t = html.escape((t or '').strip())
    parts = re.split(r'(?<=[.!?])\s+', t)
    if len(parts) > 1:
        return ' '.join(parts[:-1]) + f' <em>{parts[-1]}</em>'
    return t


def main():
    argv = sys.argv[1:]
    kit_src = None
    if '--kit' in argv:
        i = argv.index('--kit')
        kit_src = argv[i + 1]
        del argv[i:i + 2]
    if len(argv) != 3 or argv[0] not in FORMATS:
        sys.exit(__doc__)
    fmt, work, name = argv
    os.makedirs(work, exist_ok=True)
    kit = os.path.join(work, 'kit')
    if kit_src and os.path.abspath(kit_src) != os.path.abspath(kit):
        if os.path.exists(kit):
            sys.exit(f'{kit} already exists; remove it or drop --kit.')
        shutil.copytree(kit_src, kit)
    if not os.path.exists(os.path.join(kit, 'kit.css')):
        sys.exit(f'No brand kit at {kit}. Run: python3 brand_from_site.py <url> {kit} && python3 make_kit.py {kit}')
    brand = json.load(open(os.path.join(kit, 'brand.json')))
    dst = os.path.join(work, f'{name}.html')
    if os.path.exists(dst):
        sys.exit(f'{dst} already exists; pick another name or edit it directly.')
    s = open(os.path.join(TEMPLATES, f'{fmt}.html')).read()
    bname = html.escape(brand.get('name') or 'Your brand')
    logo = next((f'kit/brand/{f}' for f in sorted(os.listdir(os.path.join(kit, 'brand'))) if f.startswith('logo.')), None) \
        if os.path.isdir(os.path.join(kit, 'brand')) else None
    mark = next((f'kit/brand/{f}' for f in sorted(os.listdir(os.path.join(kit, 'brand'))) if f.startswith('mark.')), None) \
        if os.path.isdir(os.path.join(kit, 'brand')) else None
    icon = (brand.get('logo_type') or 'icon') != 'wordmark'
    if logo and not icon:
        lockup = f'<div class="brand wordmark"><img class="brand-logo" src="{logo}" alt="{bname}"></div>'
    elif logo:
        lockup = f'<div class="brand icon"><img class="brand-logo" src="{logo}" alt=""><span class="brand-name">{bname}</span></div>'
    else:
        lockup = f'<div class="brand"><span class="brand-name">{bname}</span></div>'
    url = re.sub(r'^https?://(www\.)?', '', (brand.get('url') or '').rstrip('/'))
    tag = tagline_html(brand.get('tagline')) or bname
    # Footer call to action from the First run: "<text>: <link>" replaces the plain url in the footer only.
    cta = brand.get('cta') or {}
    cta_text = (cta.get('text') or '').strip()
    cta_url = re.sub(r'^https?://(www\.)?', '', (cta.get('url') or '').strip().rstrip('/'))
    foot = ': '.join(x for x in (html.escape(cta_text), html.escape(cta_url)) if x)
    if foot:
        s = s.replace('<span class="url mono">{{URL}}</span>', f'<span class="url mono">{foot}</span>')
    s = (s.replace('{{BRAND_LOCKUP}}', lockup).replace('{{BRAND_NAME}}', bname).replace('{{TAGLINE}}', tag)
          .replace('{{URL}}', html.escape(url)).replace('{{MARK_IMG}}', f'<img src="{mark}" alt="">' if mark else ''))
    open(dst, 'w').write(s)
    print(f'created {dst} (format: {fmt}, brand: {brand.get("name")}). Now rewrite the sample copy for the prompt.')


if __name__ == '__main__':
    main()
