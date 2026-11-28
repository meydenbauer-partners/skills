#!/usr/bin/env python3
"""Build the OM as a PowerPoint file with native, editable text from the same export, copy file
and profile as build_html.py. Needs python-pptx (`pip install python-pptx`).

    python3 build_pptx.py --content content.json --results data/frozen/results.csv \
        --profile om-builder-profile.md --out build/

Every figure comes from the export. Missing or flagged figures print as bracketed placeholders in
bold amber and are listed in build/build-report-pptx.json. No slide is a flattened picture.
Exit codes: 0 built, nothing open. 1 nothing built. 2 built with placeholders: not sendable.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omlib  # noqa: E402

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt
except ImportError:
    print("python-pptx is not installed. Run: pip install python-pptx")
    sys.exit(1)

W, H = 11.0, 8.5
AMBER = RGBColor(0x8A, 0x5A, 0x00)


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def first_font(stack):
    return stack.split(",")[0].strip().strip("'\"")


class Deck:
    def __init__(self, prof, binder, content_dir):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.c, f = omlib.tokens(prof)
        self.c.setdefault("card", omlib.mix(self.c["paper"], self.c["primary"], 0.05))
        self.hf, self.bf = first_font(f["heading"]), first_font(f["body"])
        self.b, self.prof, self.dir = binder, prof, content_dir
        self.logo = omlib.profile_path(prof, prof.get("logo"))
        self.logo_note = None
        if self.logo and self.logo.lower().endswith(".svg"):
            self.logo, self.logo_note = None, "logo is SVG, which PowerPoint cannot place; upload a PNG"
        self.footer = (prof.get("footer_legend") or "").strip()
        self.open_profile = [] if self.footer else ["footer legend: not in the profile"]
        self.missing_images = []
        self.typed = []
        if self.logo_note:
            self.open_profile.append(self.logo_note)

    def box(self, slide, x, y, w, h, fill=None):
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.line.fill.background()
        shp.shadow.inherit = False
        if fill:
            shp.fill.solid()
            shp.fill.fore_color.rgb = rgb(fill)
        else:
            shp.fill.background()
        return shp

    def text(self, slide, x, y, w, h, s, size=12, color=None, font=None, bold=False, page="?", align=None,
             upper=False, check=True):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        paras = s if isinstance(s, list) else [s]
        for i, ptext in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            if align:
                p.alignment = align
            p.space_after = Pt(size * 0.6)
            if check:
                self.typed += omlib.typed_numbers(ptext, page)
            for piece, ok in self.b.text(ptext, page):  # tokens resolve before any uppercasing
                r = p.add_run()
                r.text = piece.upper() if upper else piece
                r.font.size = Pt(size)
                r.font.name = font or self.bf
                r.font.bold = bold or not ok
                r.font.color.rgb = AMBER if not ok else rgb(color or self.c["ink"])
        return tb

    def fig(self, cell, page):
        if isinstance(cell, dict) and "fig" in cell:
            return self.b.figure(cell["fig"], cell.get("format"), page)
        raw = cell.get("text", "") if isinstance(cell, dict) else str(cell)
        if not (isinstance(cell, dict) and cell.get("not_a_figure")):
            self.typed += omlib.typed_numbers(raw, page)
        pieces = self.b.text(raw, page)  # resolves {{fig:...}} tokens and records use and placeholders
        return "".join(piece for piece, _ in pieces), all(ok for _, ok in pieces)

    def footer_bar(self, slide, n):
        self.box(slide, 0, H - 0.55, W, 0.55, self.c["primary"])
        legend = self.footer or "[COUNSEL TEXT: footer legend]"
        self.text(slide, 0.7, H - 0.5, 8.8, 0.45, legend, 7.5, self.c["paper"], check=False)
        self.text(slide, W - 1.2, H - 0.47, 0.6, 0.4, str(n), 9, self.c["paper"], bold=True, align=PP_ALIGN.RIGHT, check=False)

    def head(self, slide, s, pid, dark=False):
        y = 0.55
        ink = self.c["paper"] if dark else self.c["primary"]
        if s.get("eyebrow"):
            self.text(slide, 0.7, y, 9.6, 0.35, s["eyebrow"], 10, self.c["accent"], bold=True, page=pid, upper=True)
            y += 0.35
        self.text(slide, 0.7, y, 9.6, 0.7, s.get("title", ""), 28, ink, self.hf, page=pid)
        y += 0.75
        if s.get("subtitle"):
            self.text(slide, 0.7, y, 9.6, 0.4, s["subtitle"], 13, self.c["muted"] if not dark else self.c["paper"], page=pid)
        return 1.8

    def table(self, slide, tb, x, y, w, pid):
        cols, rows = tb.get("columns", []), tb.get("rows", [])
        if not cols:
            return y
        rh = 0.32
        hdr = 1 if any(str(c).strip() for c in cols) else 0
        t = slide.shapes.add_table(len(rows) + hdr, len(cols), Inches(x), Inches(y), Inches(w), Inches(rh * (len(rows) + hdr))).table
        for j, c in enumerate(cols if hdr else []):
            cell = t.cell(0, j)
            self.typed += omlib.typed_numbers(str(c), pid)
            cell.text = self.b.plain(c, pid)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(self.c["primary"])
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size, r.font.bold, r.font.name = Pt(10), True, self.bf
                    r.font.color.rgb = rgb(self.c["paper"])
        for i, row in enumerate(rows, hdr):
            for j, c in enumerate(row):
                text, ok = self.fig(c, pid)
                cell = t.cell(i, j)
                cell.text = text
                cell.fill.background()
                for p in cell.text_frame.paragraphs:
                    if j > 0:
                        p.alignment = PP_ALIGN.RIGHT
                    for r in p.runs:
                        r.font.size, r.font.name, r.font.bold = Pt(10), self.bf, not ok
                        r.font.color.rgb = AMBER if not ok else rgb(self.c["ink"])
        return y + rh * (len(rows) + 1) + 0.2

    def stats(self, slide, items, y0, pid):
        if not items:
            return y0
        n = min(len(items), 4)
        gap, w = 0.2, (9.6 - 0.2 * (n - 1)) / n
        rows = (len(items) + 3) // 4  # four per row, extra items wrap like the HTML grid
        for i, st in enumerate(items):
            x = 0.7 + (i % 4) * (w + gap)
            y = y0 + (i // 4) * 1.3
            self.box(slide, x, y, w, 1.1, self.c["card"])
            self.box(slide, x, y, w, 0.05, self.c["accent"])
            v, ok = self.fig(st, pid)
            self.text(slide, x + 0.1, y + 0.12, w - 0.2, 0.5, v, 22, self.c["primary"], self.hf, bold=not ok, page=pid, check=False)
            self.text(slide, x + 0.1, y + 0.7, w - 0.2, 0.35, st.get("label", ""), 9, self.c["muted"], page=pid, upper=True)
        return y0 + rows * 1.3

    def image(self, slide, rel, x, y, w, h, page="?"):
        p = rel if os.path.isabs(rel) else os.path.join(self.dir, rel)
        if os.path.exists(p):
            slide.shapes.add_picture(p, Inches(x), Inches(y), Inches(w), Inches(h))
            return True
        self.missing_images.append({"page": page, "image": rel})
        return False

    def page(self, s, n):
        pid, pat = s.get("id"), s.get("pattern", "narrative")
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        dark = pat in ("cover", "back")
        self.box(slide, 0, 0, W, H, self.c["primary"] if dark else self.c["paper"])
        name = self.prof.get("sponsor_name") or "[SPONSOR NAME]"
        if dark:
            if pat == "cover" and s.get("image"):
                self.image(slide, s["image"], 0, 0, W, H - 0.55, pid)
                self.box(slide, 0, 4.2, W, 3.75, self.c["primary"])
            if self.logo:
                slide.shapes.add_picture(self.logo, Inches(0.8), Inches(0.6), height=Inches(0.8))
            else:
                self.text(slide, 0.8, 0.6, 6, 0.5, name, 14, self.c["accent"], bold=True)
            if s.get("eyebrow"):
                self.text(slide, 0.8, 4.2, 9.4, 0.4, s["eyebrow"], 10, self.c["accent"], bold=True, page=pid, upper=True)
            self.text(slide, 0.8, 4.6, 9.4, 1.2, s.get("title", ""), 36, self.c["paper"], self.hf, page=pid)
            if s.get("subtitle"):
                self.text(slide, 0.8, 5.8, 9.4, 0.5, s["subtitle"], 14, self.c["paper"], page=pid)
            body = s.get("body") or []
            body = [body] if isinstance(body, str) else list(body)
            if pat == "back":
                contact = [str(c) for c in (self.prof.get("contact") or []) if str(c).strip()]
                if not contact:
                    self.open_profile.append("back page: no contact lines in the profile")
                self.typed += [t for x in body for t in omlib.typed_numbers(x, pid)]
                body += contact or ["[CONTACT: add contact lines to the profile]"]
                if body:  # contact lines are the sponsor's own, so they are not scanned
                    self.text(slide, 0.8, 6.4, 9.4, 1.0, body, 12, self.c["paper"], page=pid, check=False)
            elif body:
                self.text(slide, 0.8, 6.4, 9.4, 1.0, body, 12, self.c["paper"], page=pid)
        else:
            y = self.head(slide, s, pid)
            body = s.get("body") or []
            body = [body] if isinstance(body, str) else body
            if pat == "legal":
                p = omlib.profile_path(self.prof, self.prof.get("disclaimer_file"))
                if p:
                    txt = open(p, encoding="utf-8").read()
                    body = omlib.counsel_paragraphs(txt)
                    if not body:
                        body = [omlib.COUNSEL]
                        self.open_profile.append("legal page: the disclaimer file is empty")
                else:
                    body = [omlib.COUNSEL]
                    self.open_profile.append("legal page: no disclaimer file in the profile")
                self.text(slide, 0.7, y, 9.6, 5.8, body, 9, page=pid, check=False)  # counsel text, verbatim
            elif pat in ("split", "sponsor"):
                y = self.stats(slide, s.get("stats"), y, pid) if pat == "sponsor" else y
                self.text(slide, 0.7, y, 5.4, 5.0, body + s.get("bullets", []), 11, page=pid)
                ry = y
                if s.get("image") and self.image(slide, s["image"], 6.4, ry, 3.9, 2.4, pid):
                    ry += 2.6
                if s.get("facts"):
                    ry = self.table(slide, {"columns": ["", ""], "rows": [[{"text": f.get("label", "")}, f] for f in s["facts"]]}, 6.4, ry, 3.9, pid)
                if s.get("table"):
                    self.table(slide, s["table"], 6.4, ry, 3.9, pid)
            else:
                if pat not in ("stats", "table") and s.get("image"):
                    # Narrative pages lead with their image, as the HTML build does.
                    ih = min(3.0, max(1.2, H - 1.6 - y - 1.8))
                    if self.image(slide, s["image"], 0.7, y, 9.6, ih, pid):
                        y += ih + 0.25
                y = self.stats(slide, s.get("stats"), y, pid)
                if body or s.get("bullets"):
                    self.text(slide, 0.7, y, 9.6, 1.6, body + s.get("bullets", []), 11, page=pid)
                    y += 0.4 * (len(body) + len(s.get("bullets", []))) + 0.3
                if s.get("table"):
                    y = self.table(slide, s["table"], 0.7, y, 9.6, pid)
            if s.get("note"):
                self.text(slide, 0.7, H - 1.25, 9.6, 0.35, s["note"], 8.5, self.c["muted"], page=pid)
            if s.get("source_line"):
                self.text(slide, 0.7, H - 0.9, 9.6, 0.3, s["source_line"], 8, self.c["muted"], page=pid, check=False)
        self.footer_bar(slide, n)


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
    b = omlib.Binder(results, prof)
    d = Deck(prof, b, os.path.dirname(os.path.abspath(a.content)))
    pages = content.get("pages") or []
    for i, s in enumerate(pages, 1):
        d.page(s, i)
    os.makedirs(a.out, exist_ok=True)
    out = os.path.join(a.out, "om.pptx")
    d.prs.save(out)
    rep = {"pptx": out, "slides": len(pages), "figures_used": b.used, "placeholders": b.placeholders,
           "rounded_for_display": b.rounded,
           "profile_placeholders": d.open_profile, "missing_images": d.missing_images, "typed_numbers": d.typed, "dash_hits": omlib.dash_hits(content),
           "results_sha256": omlib.sha256_file(a.results)}
    json.dump(rep, open(os.path.join(a.out, "build-report-pptx.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"Built {out}: {len(pages)} slides, {len(b.used)} figures bound, {len(b.placeholders)} figure placeholders, "
          f"{len(d.open_profile)} profile placeholders")
    for ph in b.placeholders:
        print(f"  {ph['state']}: {ph['id']} on page {ph['page']}")
    for t in d.typed:
        print(f"  TYPED NUMBER (bind it to the export or confirm it is not a figure): {t['text']!r} on page {t['page']}")
    for mi in d.missing_images:
        print(f"  MISSING IMAGE: {mi['image']} on page {mi['page']}")
    return 2 if (b.placeholders or d.open_profile or d.missing_images or d.typed or rep["dash_hits"]) else 0


if __name__ == "__main__":
    sys.exit(main())
