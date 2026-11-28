#!/usr/bin/env python3
"""Build the OM as one self-contained HTML file from the export, the copy file and the profile.

    python3 build_html.py --content content.json --results data/frozen/results.csv \
        --profile om-builder-profile.md --out build/

Python 3 standard library only. Every figure comes from a {{fig:id}} token or a `fig` field that
names a row in results.csv. A figure that is missing, CONFLICT, UNSOURCED or "cell not cited" in
the export prints as a highlighted bracketed placeholder and is listed in build/build-report.json.
The template never computes a figure.

Exit codes: 0 built, nothing open. 1 nothing built (bad input). 2 built with placeholders,
typed numbers, dashes or contrast failures to resolve: not sendable.
"""

import argparse
import base64
import html
import json
import mimetypes
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omlib  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.join(HERE, "..", "assets", "template", "om.css")
PATTERNS = ("cover", "legal", "stats", "split", "table", "narrative", "sponsor", "back")
NUMBER, LABEL = omlib.NUMBER, omlib.LABEL


def data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


class Page:
    def __init__(self, spec, n, b, ctx):
        self.s, self.n, self.b, self.ctx = spec, n, b, ctx
        self.pid = spec.get("id") or f"page-{n}"

    def t(self, s, check=True):
        """Escape copy and replace figure tokens; placeholders get the .ph highlight.
        Digits typed outside a token are listed for review, since a figure must come from the export."""
        out = []
        for text, ok in self.b.text(s or "", self.pid):
            out.append(html.escape(text) if ok else f'<span class="ph">{html.escape(text)}</span>')
        if check:
            self.ctx["typed"] += omlib.typed_numbers(s, self.pid)
        return "".join(out)

    def cell(self, c, numeric=False):
        if isinstance(c, dict) and "fig" in c:
            text, ok = self.b.figure(c["fig"], c.get("format"), self.pid)
            body = html.escape(text) if ok else f'<span class="ph">{html.escape(text)}</span>'
            return body, True
        if isinstance(c, dict):
            return self.t(c.get("text", ""), check=not c.get("not_a_figure")), numeric
        return self.t(str(c)), numeric

    def paras(self, key="body"):
        v = self.s.get(key) or []
        v = [v] if isinstance(v, str) else v
        return "".join(f"<p>{self.t(p)}</p>" for p in v)

    def bullets(self):
        v = self.s.get("bullets") or []
        return ("<ul>" + "".join(f"<li>{self.t(x)}</li>" for x in v) + "</ul>") if v else ""

    def image(self, cls="img"):
        rel = self.s.get("image")
        if not rel:
            return ""
        p = rel if os.path.isabs(rel) else os.path.join(self.ctx["content_dir"], rel)
        if not os.path.exists(p):
            self.ctx["missing_images"].append({"page": self.pid, "image": rel})
            return f'<div class="imgbox"><span class="ph">[IMAGE: {html.escape(rel)} not found]</span></div>'
        self.ctx["images"].append({"page": self.pid, "image": rel, "bytes": os.path.getsize(p)})
        alt = html.escape(self.s.get("image_alt", ""))
        return f'<img class="{cls}" src="{data_uri(p)}" alt="{alt}">'

    def stats(self):
        items = self.s.get("stats") or []
        if not items:
            return ""
        cells = []
        for st in items:
            v, _ = self.cell(st)
            cells.append(f'<div class="stat"><div class="v">{v}</div><div class="l">{self.t(st.get("label", ""))}</div></div>')
        return f'<div class="stats" style="--cols:{min(len(items), 4)}">' + "".join(cells) + "</div>"

    def table(self):
        tb = self.s.get("table")
        if not tb:
            return ""
        cols = tb.get("columns", [])
        num_cols = set(tb.get("numeric_columns", range(1, len(cols))))
        head = "".join(f'<th class="{"n" if i in num_cols else ""}">{self.t(c)}</th>' for i, c in enumerate(cols))
        body = []
        for row in tb.get("rows", []):
            tds = []
            for i, c in enumerate(row):
                v, _ = self.cell(c)
                tds.append(f'<td class="{"n" if i in num_cols else ""}">{v}</td>')
            body.append("<tr>" + "".join(tds) + "</tr>")
        return f'<table class="{tb.get("class", "")}"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'

    def facts(self):
        fs = self.s.get("facts") or []
        if not fs:
            return ""
        rows = "".join(f"<tr><td>{self.t(f.get('label', ''))}</td><td class=\"n\">{self.cell(f)[0]}</td></tr>" for f in fs)
        return f'<table class="facts"><tbody>{rows}</tbody></table>'

    def head(self):
        out = ""
        if self.s.get("eyebrow"):
            out += f'<div class="eyebrow">{self.t(self.s["eyebrow"])}</div>'
        out += f"<h1>{self.t(self.s.get('title', ''))}</h1>"
        if self.s.get("subtitle"):
            out += f'<div class="subtitle">{self.t(self.s["subtitle"])}</div>'
        return out

    def footer(self):
        legend = self.ctx["footer"]
        return (f'<div class="footer"><div class="legend">{legend}</div>'
                f'<div class="num">{self.n}</div></div>')

    def extras(self):
        out = ""
        if self.s.get("note"):
            out += f'<p class="note">{self.t(self.s["note"])}</p>'
        if self.s.get("source_line"):
            out += f'<div class="source">{self.t(self.s["source_line"], check=False)}</div>'
        return out

    def render(self):
        p = self.s.get("pattern", "narrative")
        logo = self.ctx["logo"]
        if p == "cover":
            hero = f'<div class="hero">{self.image()}</div>' if self.s.get("image") else ""
            return (f'<section class="page dark cover" data-page="{self.pid}">{hero}{logo}'
                    f'<div class="inner">{self.head()}{self.paras()}</div>{self.footer()}</section>')
        if p == "back":
            return (f'<section class="page dark back" data-page="{self.pid}"><div class="inner">{logo}'
                    f'{self.head()}{self.paras()}{self.ctx["contact_html"]}</div>{self.footer()}</section>')
        if p == "legal":
            body = self.ctx["disclaimer_html"]
            return (f'<section class="page legal" data-page="{self.pid}">{self.head()}'
                    f'<div class="content">{body}</div>{self.footer()}</section>')
        if p == "split":
            left = self.paras() + self.bullets()
            right = (self.image() if self.s.get("image") else "") + self.facts() + self.table()
            inner = f'<div class="split"><div>{left}</div><div>{right}</div></div>'
        elif p == "stats":
            inner = self.stats() + self.paras() + self.bullets() + self.table()
        elif p == "table":
            inner = self.paras() + self.table() + self.bullets()
        elif p == "sponsor":
            inner = self.stats() + f'<div class="split"><div>{self.paras()}{self.bullets()}</div><div>{self.table()}</div></div>'
        else:
            img = f'<div class="imgbox">{self.image()}</div>' if self.s.get("image") else ""
            inner = img + self.paras() + self.bullets() + self.stats() + self.table()
        return (f'<section class="page" data-page="{self.pid}">{self.head()}'
                f'<div class="content">{inner}{self.extras()}</div>{self.footer()}</section>')


def disclaimer_html(prof, ctx):
    p = omlib.profile_path(prof, prof.get("disclaimer_file"))
    if not p:
        ctx["profile_placeholders"].append("legal page: no disclaimer file in the profile")
        return f'<p><span class="ph">{html.escape(omlib.COUNSEL)}</span></p>'
    text = open(p, encoding="utf-8").read()
    paras = omlib.counsel_paragraphs(text)
    if not paras:
        ctx["profile_placeholders"].append("legal page: the disclaimer file is empty")
        return f'<p><span class="ph">{html.escape(omlib.COUNSEL)}</span></p>'
    return "".join(f"<p>{html.escape(x)}</p>" for x in paras)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--content", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        content = json.load(open(a.content, encoding="utf-8"))
        results = omlib.reconcile(omlib.load_results(a.results))
        prof = omlib.load_profile(a.profile)
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}")
        return 1
    pages = content.get("pages") or []
    bad = [p.get("id") for p in pages if p.get("pattern", "narrative") not in PATTERNS]
    ids = [p.get("id") for p in pages]
    if not pages or bad or len(set(ids)) != len(ids) or None in ids:
        print(f"ERROR: content.json needs pages with unique ids and patterns from {PATTERNS}; bad: {bad}")
        return 1
    colors, fonts = omlib.tokens(prof)
    colors.setdefault("card", omlib.mix(colors["paper"], colors["primary"], 0.05))
    colors.setdefault("rule", omlib.mix(colors["paper"], colors["primary"], 0.18))
    if "accent_ink" not in colors:
        colors["accent_ink"] = colors["accent"] if omlib.contrast(colors["accent"], colors["paper"]) >= 4.5 else colors["primary"]
    ctx = {"content_dir": os.path.dirname(os.path.abspath(a.content)), "typed": [], "images": [],
           "missing_images": [], "profile_placeholders": []}
    footer = (prof.get("footer_legend") or "").strip()
    if footer:
        ctx["footer"] = html.escape(footer)
    else:
        ctx["footer"] = '<span class="ph">[COUNSEL TEXT: footer legend]</span>'
        ctx["profile_placeholders"].append("footer legend: not in the profile")
    logo = omlib.profile_path(prof, prof.get("logo"))
    name = html.escape(prof.get("sponsor_name") or "[SPONSOR NAME]")
    ctx["logo"] = f'<img class="logo" src="{data_uri(logo)}" alt="{name}">' if logo else f'<div class="logo eyebrow">{name}</div>'
    ctx["disclaimer_html"] = disclaimer_html(prof, ctx)
    contact = [c for c in (prof.get("contact") or []) if str(c).strip()]
    if contact:
        ctx["contact_html"] = "".join(f"<p>{html.escape(str(c))}</p>" for c in contact)
    else:
        ctx["contact_html"] = '<p><span class="ph">[CONTACT: add contact lines to the profile]</span></p>'
        ctx["profile_placeholders"].append("back page: no contact lines in the profile")
    b = omlib.Binder(results, prof)
    body = "".join(Page(p, i, b, ctx).render() for i, p in enumerate(pages, 1))
    var = "".join(f"--{k.replace('_', '-')}:{v};" for k, v in colors.items())
    var += f"--font-heading:{fonts['heading']};--font-body:{fonts['body']};"
    title = html.escape(content.get("deal", {}).get("title") or "Offering Memorandum")
    css = open(CSS, encoding="utf-8").read()
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
           f"<style>:root{{{var}}}\n{css}</style></head><body>{body}</body></html>")
    os.makedirs(a.out, exist_ok=True)
    out_html = os.path.join(a.out, "om.html")
    open(out_html, "w", encoding="utf-8").write(doc)
    dashes = omlib.dash_hits(content) + (["profile"] if any(d in json.dumps(prof, ensure_ascii=False) for d in omlib.DASHES) else [])
    contrast = omlib.contrast_report(colors)
    report = {
        "html": out_html, "pages": len(pages), "page_ids": ids,
        "results_sha256": omlib.sha256_file(a.results),
        "figures_used": b.used, "placeholders": b.placeholders, "rounded_for_display": b.rounded,
        "profile_placeholders": ctx["profile_placeholders"],
        "typed_numbers": ctx["typed"], "dash_hits": dashes,
        "images": ctx["images"], "missing_images": ctx["missing_images"],
        "contrast": contrast, "fonts": fonts,
    }
    json.dump(report, open(os.path.join(a.out, "build-report.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    open_items = (len(b.placeholders) + len(ctx["profile_placeholders"]) + len(ctx["typed"]) + len(dashes)
                  + len(ctx["missing_images"]) + sum(1 for c in contrast if not c["pass"]))
    print(f"Built {out_html}: {len(pages)} pages, {len(b.used)} figures bound, "
          f"{len(b.placeholders)} figure placeholders, {len(ctx['profile_placeholders'])} profile placeholders, "
          f"{len(ctx['typed'])} typed numbers to review, {len(dashes)} dash hits, "
          f"{sum(1 for c in contrast if not c['pass'])} contrast failures")
    for ph in b.placeholders:
        print(f"  {ph['state']}: {ph['id']} on page {ph['page']}")
    for r in b.rounded:
        print(f"  ROUNDED FOR DISPLAY (check the sponsor's rule covers it): {r['id']} shows {r['shown']}, export holds {r['exact']} on page {r['page']}")
    for t in ctx["typed"]:
        print(f"  TYPED NUMBER (bind it to the export or confirm it is not a figure): {t['text']!r} on page {t['page']}")
    return 2 if open_items else 0


if __name__ == "__main__":
    sys.exit(main())
