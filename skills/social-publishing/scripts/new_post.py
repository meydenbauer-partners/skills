#!/usr/bin/env python3
"""Start a still post in the user's brand.

Usage: python3 new_post.py <profile.md> <workDir> <name> [--size feed|square|landscape|story] [--theme dark|light]

Reads the JSON block in social-publishing-profile.md, writes <workDir>/kit/brand.css (colors,
fonts) once per work folder, copies the logo files it names into <workDir>/kit/brand/, and writes
<workDir>/<name>.html from the template with the size and theme set. Never overwrites a post.
"""
import argparse, json, os, re, shutil, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZES = {"feed": (1080, 1350), "square": (1080, 1080), "landscape": (1200, 627), "story": (1080, 1920)}


def read_profile(path):
    text = open(path, encoding="utf-8").read()
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if not blocks:
        sys.exit(f"No JSON block in {path}. Finish the First run first.")
    return json.loads(blocks[-1]), os.path.dirname(os.path.abspath(path))


def theme_css(sel, c):
    return (f".{sel}{{--bg:{c['bg']};--surface:{c.get('surface', c['bg'])};--ink:{c['ink']};"
            f"--ink-soft:{c.get('ink_soft', c['ink'])};--accent:{c.get('accent', c['ink'])};"
            f"--rule:color-mix(in srgb,{c['ink']} 16%,transparent)}}")


FONT_EXT = {".woff2": "woff2", ".woff": "woff", ".ttf": "truetype", ".otf": "opentype"}
WEIGHTS = [("thin", 100), ("extralight", 200), ("light", 300), ("regular", 400), ("book", 400),
           ("medium", 500), ("semibold", 600), ("demibold", 600), ("extrabold", 800), ("bold", 700),
           ("black", 900), ("heavy", 900)]


def _squash(x):
    return re.sub(r"[^a-z0-9]", "", x.lower())


def font_faces(fams, fonts_dir):
    """@font-face rules for licensed files in kit/fonts/, matched to a family by file name."""
    if not os.path.isdir(fonts_dir):
        return "", set()
    rules, found = [], set()
    for fn in sorted(os.listdir(fonts_dir)):
        stem, ext = os.path.splitext(fn)
        if ext.lower() not in FONT_EXT:
            continue
        key = _squash(stem)
        fam = next((f for f in sorted(fams, key=len, reverse=True) if _squash(f) and key.startswith(_squash(f))), None)
        if not fam:
            print(f"WARNING: {fn} in kit/fonts/ matches no profile font family; file name should start with the family name.")
            continue
        rest = key[len(_squash(fam)):]
        italic = "italic" in rest
        m = re.search(r"(\d{3})", rest)
        weight = int(m.group(1)) if m else next((w for name, w in WEIGHTS if name in rest), 400)
        if re.search(r"variable|vf|wght", rest):
            weight = "100 900"
        url = "fonts/" + urllib.parse.quote(fn)
        rules.append(f"@font-face{{font-family:'{fam}';src:url('{url}') format('{FONT_EXT[ext.lower()]}');"
                     f"font-weight:{weight};font-style:{'italic' if italic else 'normal'};font-display:block}}")
        found.add(fam)
    return "\n".join(rules) + ("\n" if rules else ""), found


def brand_css(p, fonts_dir=os.path.join("kit", "fonts")):
    f = p.get("fonts", {})
    fams = [x for x in (f.get("display"), f.get("body"), f.get("mono")) if x]
    faces, local = font_faces(fams, fonts_dir)
    remote = [x for x in fams if x not in local]
    imp = ""
    if remote:
        q = "&".join("family=" + urllib.parse.quote_plus(x) + ":ital,wght@0,400;0,500;0,600;1,400" for x in remote)
        imp = f"@import url('https://fonts.googleapis.com/css2?{q}&display=block');\n"
    css = imp + faces + ":root{"
    css += f"--display:'{f.get('display', 'Georgia')}',Georgia,serif;"
    css += f"--body:'{f.get('body', 'system-ui')}',system-ui,sans-serif;"
    css += f"--mono:'{f.get('mono', 'ui-monospace')}',ui-monospace,monospace}}\n"
    for name in ("dark", "light"):
        if p.get(name):
            css += theme_css("theme-" + name, p[name]) + "\n"
    return css


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("workdir")
    ap.add_argument("name")
    ap.add_argument("--size", default="feed", choices=sorted(SIZES))
    ap.add_argument("--theme", choices=["dark", "light"])
    a = ap.parse_args()
    p, pdir = read_profile(a.profile)
    theme = a.theme or p.get("default_theme", "dark")
    if not p.get(theme):
        sys.exit(f"The profile has no '{theme}' colors. Add them or use --theme {'light' if theme == 'dark' else 'dark'}.")
    os.makedirs(os.path.join(a.workdir, "kit", "brand"), exist_ok=True)
    css_path = os.path.join(a.workdir, "kit", "brand.css")
    src_fonts = os.path.join(pdir, "brand", "fonts")
    if os.path.isdir(src_fonts):
        dst_fonts = os.path.join(a.workdir, "kit", "fonts")
        os.makedirs(dst_fonts, exist_ok=True)
        for fn in os.listdir(src_fonts):
            if os.path.splitext(fn)[1].lower() in FONT_EXT and not os.path.exists(os.path.join(dst_fonts, fn)):
                shutil.copy(os.path.join(src_fonts, fn), dst_fonts)
    if not os.path.exists(css_path):
        cwd = os.getcwd()
        os.chdir(a.workdir)
        open("kit/brand.css", "w", encoding="utf-8").write(brand_css(p))
        os.chdir(cwd)
    logos = {}
    for key in ("logo_dark", "logo_light"):
        src = p.get(key)
        if src:
            src_abs = src if os.path.isabs(src) else os.path.join(pdir, src)
            if os.path.exists(src_abs):
                fname = key.replace("_", "-") + "-" + os.path.basename(src_abs)  # dark and light never collide
                dst = os.path.join(a.workdir, "kit", "brand", fname)
                shutil.copy(src_abs, dst)  # always refresh so a changed logo in the profile is picked up
                logos[key] = "kit/brand/" + fname
            else:
                print(f"WARNING: {key} file not found: {src_abs}. The post shows the name as text.")
    out = os.path.join(a.workdir, a.name + ".html")
    if os.path.exists(out):
        sys.exit(f"{out} exists; pick another name or edit it directly")
    html = open(os.path.join(ROOT, "assets", "templates", "post.html"), encoding="utf-8").read()
    html = html.replace('class="size-feed theme-dark"', f'class="size-{a.size} theme-{theme}"')
    html = html.replace("{{NAME}}", p.get("name", ""))
    html = html.replace("{{SITE}}", re.sub(r"^https?://(www\.)?", "", p.get("url", "")).rstrip("/"))
    html = html.replace("{{LOGO_DARK}}", logos.get("logo_dark", ""))
    html = html.replace("{{LOGO_LIGHT}}", logos.get("logo_light", ""))
    open(out, "w", encoding="utf-8").write(html)
    w, h = SIZES[a.size]
    print(f"Wrote {out}. Render with: node {os.path.join(HERE, 'render_still.cjs')} {out} {os.path.join(a.workdir, a.name)}.png {w} {h}")


if __name__ == "__main__":
    main()
