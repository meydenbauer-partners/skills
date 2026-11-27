#!/usr/bin/env python3
"""Turn rendered frames + their source HTML into the deliverable set.

Usage:
  python3 package.py <source.html> <framesDir> <outDir> <name> [--poster N] [--fps 15] [--w 800] [--h 1000]

Writes <outDir>/<name>.gif (looping, palette-optimized), <name>.mp4 (web embed),
<name>-poster.png (link preview) and <name>.html (fully self-contained: fonts, CSS,
logos and scripts inlined, so it renders in any viewer). Fails loudly if a banned
string, an unfilled {{placeholder}}, the SAMPLE-COPY marker or an un-inlined local reference remains.
"""
import argparse, base64, json, mimetypes, os, re, subprocess, tempfile

# Always refused: em/en dashes, unfilled placeholders, and the template's sample-copy marker.
# Add brand-specific words (competitor names, retired product names) to "banned_words" in kit/brand.json.
BANNED = ['\u2014', '\u2013', '{{', 'SAMPLE-COPY']


def banned_words(src_html):
    p = os.path.join(os.path.dirname(os.path.abspath(src_html)), 'kit', 'brand.json')
    try:
        return BANNED + [w for w in json.load(open(p)).get('banned_words', []) if w]
    except (OSError, ValueError):
        return BANNED


def data_uri(path):
    ext = os.path.splitext(path)[1].lower()
    mt = {'.ttf': 'font/ttf', '.woff': 'font/woff', '.woff2': 'font/woff2', '.otf': 'font/otf'}.get(ext) or mimetypes.guess_type(path)[0] or 'application/octet-stream'
    return f'data:{mt};base64,' + base64.b64encode(open(path, 'rb').read()).decode()


def inline(src_html):
    base = os.path.dirname(os.path.abspath(src_html))
    s = open(src_html).read()

    def css_with_fonts(css, css_dir):
        return re.sub(r'url\((?!data:|https?:)([^)\'"]+)\)', lambda m: f'url({data_uri(os.path.join(css_dir, m.group(1)))})', css)

    def link(m):
        p = os.path.join(base, m.group(1))
        return '<style>' + css_with_fonts(open(p).read(), os.path.dirname(p)) + '</style>'

    s = re.sub(r'<link rel="stylesheet" href="(?!https?:)([^"]+)">', link, s)
    s = re.sub(r'<script src="(?!https?:)([^"]+)"></script>', lambda m: '<script>' + open(os.path.join(base, m.group(1))).read() + '</script>', s)
    s = re.sub(r'src="(?!data:|https?:|#|\'|\$\{)([^"]+\.(?:png|jpe?g|svg|webp|gif))"', lambda m: f'src="{data_uri(os.path.join(base, m.group(1)))}"', s)
    s = css_with_fonts(s, base) if 'url(' in s else s
    left = re.findall(r'(?:src|href)="(?!data:|#|https?:|\'|\$\{)[^"]+"', s)
    assert not left and 'file:///' not in s, f'un-inlined references: {left[:3]}'
    raw = open(src_html).read()
    for b in banned_words(src_html):
        assert b not in raw, f'banned string in {src_html}: {b!r}' + (' (rewrite the sample copy, then delete the SAMPLE-COPY comment)' if b == 'SAMPLE-COPY' else '')
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source'); ap.add_argument('frames'); ap.add_argument('out'); ap.add_argument('name')
    ap.add_argument('--poster', type=int, default=30); ap.add_argument('--fps', type=int, default=15)
    ap.add_argument('--w', type=int, default=800); ap.add_argument('--h', type=int, default=1000)
    a = ap.parse_args()
    page = inline(a.source)  # checks banned strings and placeholders before any encoding work
    os.makedirs(a.out, exist_ok=True)
    pat = os.path.join(a.frames, 'f%04d.png')
    scale = f'scale={a.w}:{a.h}:flags=lanczos'
    pal = tempfile.mktemp(suffix='.png')
    run = lambda c: subprocess.run(c, check=True)
    run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(a.fps), '-i', pat, '-vf', f'{scale},palettegen=max_colors=256:stats_mode=diff', pal])
    run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(a.fps), '-i', pat, '-i', pal, '-lavfi',
         f'{scale}[x];[x][1:v]paletteuse=dither=sierra2_4a:diff_mode=rectangle', '-loop', '0', f'{a.out}/{a.name}.gif'])
    run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(a.fps), '-i', pat, '-vf', f'{scale},format=yuv420p',
         '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-movflags', '+faststart', f'{a.out}/{a.name}.mp4'])
    run(['ffmpeg', '-loglevel', 'error', '-y', '-i', os.path.join(a.frames, f'f{a.poster:04d}.png'), f'{a.out}/{a.name}-poster.png'])
    open(f'{a.out}/{a.name}.html', 'w').write(page)
    sizes = {ext: round(os.path.getsize(f'{a.out}/{a.name}{ext}') / 1e6, 2) for ext in ('.gif', '.mp4', '-poster.png', '.html')}
    print(f'packaged {a.name}: ' + ', '.join(f'{k} {v} MB' for k, v in sizes.items()))
    if sizes['.gif'] > 5:
        print('WARNING: GIF over 5 MB. Reduce animated area, or render at fps 12 and re-package with --fps 12.')


if __name__ == '__main__':
    main()
