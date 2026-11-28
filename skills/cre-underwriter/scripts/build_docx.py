#!/usr/bin/env python3
"""Render a GP underwriting memo (JSON) into a Word document, in your own branding.

Usage:
    python3 build_docx.py memo.json --out "Juniper Flats GP Underwriting.docx" [--brand brand.json]

Requires python-docx. Charts come from charts.py; reference them by path.

Branding is optional and comes from you, never from this package. Pass it with --brand
or as a "brand" block inside memo.json (the flag wins). Every key is optional:
  {"firm_name": "Your Firm", "logo": "path/to/logo.png", "primary": "1F2A37",
   "accent": "2E6B8A", "display_font": "Georgia", "body_font": "Arial"}
Without branding the memo uses a neutral palette, no logo and portable fonts (Georgia and
Arial), so it looks the same in Word, Google Docs and Pages. A relative logo path is read
from the folder of the file that names it.

memo.json:
{
  "title": "...", "subtitle": "...", "eyebrow": "GP UNDERWRITING MEMO",
  "prepared_for": "...", "date": "Mar 2, 2027", "footer": "Juniper Flats Apartments",
  "verdict": {"tone": "go|conditional|no", "label": "GO AT PRICE", "text": "..."},
  "kpis": [{"value": "USD 12.6M", "label": "Max bid at 15%", "tone": "accent|primary|red|amber",
            "confidence": "80%"}],
  "sections": [{"heading": "...", "blocks": [
      {"type": "paragraph", "text": "Supports **bold**."},
      {"type": "bullets", "items": ["...", "..."]},
      {"type": "numbered", "items": ["...", "..."]},
      {"type": "callout", "tone": "info|go|conditional|no", "text": "..."},
      {"type": "image", "path": "charts/price_irr.png", "caption": "...", "width_in": 6.5},
      {"type": "table", "columns": ["A", "B"], "rows": [["x", {"text": "16.4%", "tone": "good"}]],
       "bold_rows": [2], "widths_in": [2.0, 4.5], "note": "...",
       "heat": {"cols": [1, 2, 3], "good_at": 0.15, "ok_at": 0.10}},
      {"type": "page_break"}
  ]}],
  "disclaimer": "..."
}

Cell tones: good, ok, bad, highlight. "heat" colors cells by the first
percentage found in the text: >= good_at green, >= ok_at amber, else red,
and parentheses count as negative. Put the legend in "note".
"""
import argparse
import json
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))

# Neutral default palette. A user's brand block overrides primary and accent.
NAVY = "1F2A37"      # primary ink (headings, header rows)
TEAL = "2E6B8A"      # accent
INK_SOFT = "3D4B59"
MUTED = "5B6876"
RULE = "D9DEE3"
WASH = "F2F4F6"
ZEBRA = "F8F9FA"
GOOD = "2F855A"
WARN = "B7791F"
BAD = "B83246"
NUMERIC = re.compile(r"^(about |USD )?[\(\+\-]?(USD )?\d[\d,\.]*(%|x|M|K| bps)?\)?( / [\(\d][\d,\.%x\)]*| · [\(\d][\d,\.%x\)]*)?$")
TONES = {}  # filled by apply_brand: fill, accent
F = dict(display="Georgia", body="Arial", mono="Courier New")
BRAND = {"firm_name": "", "logo": None}


def apply_brand(brand, base):
    """Set palette, fonts, firm name and logo from the user's brand block."""
    global NAVY, TEAL, TONES, F
    brand = brand or {}
    hexre = re.compile(r"^#?[0-9A-Fa-f]{6}$")
    for key in ("primary", "accent"):
        if brand.get(key) and not hexre.match(str(brand[key])):
            sys.exit(f"brand {key} must be a 6-digit hex color, got {brand[key]!r}")
    if brand.get("primary"):
        NAVY = str(brand["primary"]).lstrip("#").upper()
    if brand.get("accent"):
        TEAL = str(brand["accent"]).lstrip("#").upper()
    TONES = {
        "good": ("E3F1E8", GOOD), "go": ("E8F4EC", GOOD),
        "ok": ("FBF0D7", WARN), "conditional": ("FBF3E0", WARN),
        "bad": ("F6DEE2", BAD), "no": ("F8E6E9", BAD),
        "info": (WASH, TEAL), "highlight": ("EAF1F5", TEAL),
    }
    F = dict(display=brand.get("display_font") or "Georgia", body=brand.get("body_font") or "Arial",
             mono="Courier New")
    BRAND["firm_name"] = (brand.get("firm_name") or "").strip()
    logo = brand.get("logo")
    if logo:
        path = logo if os.path.isabs(logo) else os.path.join(base, logo)
        if not os.path.exists(path):
            sys.exit(f"brand logo not found: {path}")
        BRAND["logo"] = path


apply_brand({}, HERE)


def rgb(h):
    return RGBColor.from_string(h)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_borders(cell, **edges):
    """edges: top/left/bottom/right = (size_eighths, color) or None for nil."""
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        spec = edges.get(edge)
        if spec:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(spec[0]))
            el.set(qn("w:color"), spec[1])
        else:
            el.set(qn("w:val"), "nil")
        b.append(el)
    tcPr.append(b)


def cell_margins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("bottom", bottom), ("start", left), ("end", right)):
        el = OxmlElement(f"w:{k}")
        el.set(qn("w:w"), str(v))
        el.set(qn("w:type"), "dxa")
        m.append(el)
    tcPr.append(m)


def table_no_borders(table):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        b.append(el)
    tblPr.append(b)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def keep_row_together(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def para_border_bottom(p, color=None, size=8, space=4):
    color = color or TEAL
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single")
    bot.set(qn("w:sz"), str(size))
    bot.set(qn("w:space"), str(space))
    bot.set(qn("w:color"), color)
    bdr.append(bot)
    pPr.append(bdr)


def set_widths(table, widths_in):
    for row in table.rows:
        for cell, w in zip(row.cells, widths_in):
            cell.width = Inches(w)


def run(p, text, size=10, color=None, bold=False, font=None, italic=False, spacing=None):
    color = color or NAVY
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.font.color.rgb = rgb(color)
    r.font.bold = bold
    r.font.italic = italic
    name = font or F["body"]
    r.font.name = name
    rpr = r._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(a), name)
    if spacing is not None:
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(spacing))
        rpr.append(sp)
    return r


def rich(p, text, size=10, color=None, bold_color=None, font=None):
    """Write text with **bold** spans."""
    color = color or NAVY
    parts = re.split(r"(\*\*[^*]+\*\*)", str(text))
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run(p, part[2:-2], size, bold_color or color, bold=True, font=font)
        else:
            run(p, part, size, color, font=font)


def spacing(p, before=0, after=6, line=1.15, keep_next=False):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    pf.keep_with_next = keep_next


def first_pct(text):
    m = re.search(r"(\()?\s*(-?\d+(?:\.\d+)?)\s*%", str(text))
    if not m:
        return None
    v = float(m.group(2)) / 100
    return -abs(v) if m.group(1) else v


# ---------- blocks ----------

def add_heading(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    p.text = ""
    run(p, text, 15, NAVY, font=F["display"])
    spacing(p, before=16, after=6, line=1.0, keep_next=True)


def add_paragraph(doc, text, size=10.5, color=None, after=6):
    p = doc.add_paragraph()
    rich(p, text, size, color)
    spacing(p, after=after)
    return p


def add_list(doc, items, numbered=False):
    style = "List Number" if numbered else "List Bullet"
    for it in items:
        p = doc.add_paragraph(style=style)
        rich(p, it, 10.5)
        spacing(p, after=3)


def add_callout(doc, text, tone="info", label=None, width=7.0):
    fill, accent = TONES.get(tone, TONES["info"])
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_no_borders(t)
    c = t.cell(0, 0)
    c.width = Inches(width)
    shade(c, fill)
    cell_borders(c, left=(36, accent))
    cell_margins(c, 140, 140, 200, 200)
    p = c.paragraphs[0]
    if label:
        run(p, label.rstrip(".") + ".  ", 10.5, accent, bold=True)
    rich(p, text, 10.5, NAVY)
    spacing(p, after=0)
    gap = doc.add_paragraph()
    spacing(gap, after=4)


def add_kpis(doc, kpis, width=7.0):
    n = len(kpis)
    t = doc.add_table(rows=1, cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_no_borders(t)
    # The first tile is the answer: give it more width and a larger figure.
    shares = [1.4] + [1.0] * (n - 1)
    for i, k in enumerate(kpis):
        c = t.cell(0, i)
        c.width = Inches(width * shares[i] / sum(shares))
        shade(c, WASH)
        tone = {"accent": TEAL, "primary": NAVY, "teal": TEAL, "navy": NAVY, "red": BAD, "amber": WARN,
                "green": GOOD}.get(k.get("tone", "primary"), NAVY)
        cell_borders(c, top=(24, tone), left=(12, "FFFFFF"), right=(12, "FFFFFF"))
        cell_margins(c, 120, 120, 140, 140)
        p = c.paragraphs[0]
        run(p, k["value"], 19 if i == 0 else 14, tone, font=F["display"])
        spacing(p, after=2, line=1.0)
        p2 = c.add_paragraph()
        run(p2, k["label"], 8.5, MUTED)
        spacing(p2, after=0, line=1.05)
        if k.get("confidence"):
            p3 = c.add_paragraph()
            run(p3, f"Confidence {k['confidence']}", 8, tone, bold=True)
            spacing(p3, before=3, after=0, line=1.0)
    gap = doc.add_paragraph()
    spacing(gap, after=4)


def add_table(doc, b, width=7.0):
    cols = b["columns"]
    rows = b["rows"]
    t = doc.add_table(rows=1 + len(rows), cols=len(cols))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_no_borders(t)
    widths = b.get("widths_in")
    if not widths:
        first = min(2.6, width * 0.34) if len(cols) > 2 else width / 2
        rest = (width - first) / max(1, len(cols) - 1)
        widths = [first] + [rest] * (len(cols) - 1)
    heat = b.get("heat")
    bold_rows = set(b.get("bold_rows", []))
    # Right-align a column only when every cell in it is a number; prose stays left.
    def cell_text(v):
        return str(v.get("text", "") if isinstance(v, dict) else v).replace("**", "")
    numeric = [j > 0 and all(NUMERIC.match(cell_text(r[j])) for r in rows if cell_text(r[j]))
               for j in range(len(cols))]
    hdr = t.rows[0]
    repeat_header(hdr)
    for j, name in enumerate(cols):
        c = hdr.cells[j]
        shade(c, NAVY)
        cell_margins(c)
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.BOTTOM
        p = c.paragraphs[0]
        run(p, name, 8.5, "FFFFFF", bold=True)
        spacing(p, after=0, line=1.05)
        if numeric[j]:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for i, row in enumerate(rows):
        tr = t.rows[i + 1]
        keep_row_together(tr)
        for j, val in enumerate(row):
            c = tr.cells[j]
            cell_margins(c)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            text, tone = (val.get("text", ""), val.get("tone")) if isinstance(val, dict) else (val, None)
            if tone is None and heat and j in heat.get("cols", []):
                v = first_pct(text)
                if v is not None:
                    tone = "good" if v >= heat.get("good_at", 0.15) else "ok" if v >= heat.get("ok_at", 0.10) else "bad"
            if tone:
                shade(c, TONES[tone][0])
            elif i % 2 == 1:
                shade(c, ZEBRA)
            p = c.paragraphs[0]
            is_bold = i in bold_rows
            if is_bold:
                run(p, str(text).replace("**", ""), 9.5, NAVY, bold=True)
            else:
                rich(p, text, 9.5, NAVY if j == 0 else INK_SOFT, bold_color=NAVY)
            spacing(p, after=0, line=1.08)
            if numeric[j]:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_widths(t, widths)
    if b.get("note"):
        p = doc.add_paragraph()
        rich(p, b["note"], 8.5, MUTED)
        spacing(p, before=3, after=8)
    else:
        gap = doc.add_paragraph()
        spacing(gap, after=4)


def add_image(doc, b, base):
    path = b["path"] if os.path.isabs(b["path"]) else os.path.join(base, b["path"])
    if not os.path.exists(path):
        sys.exit(f"image not found: {path}")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Inches(b.get("width_in", 7.0)))
    spacing(p, before=4, after=2, keep_next=bool(b.get("caption")))
    if b.get("caption"):
        cp = doc.add_paragraph()
        rich(cp, b["caption"], 8.5, MUTED)
        spacing(cp, after=10)


# ---------- page furniture ----------

def page_number_field(p):
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        r = p.add_run()
        r.font.size = Pt(8)
        r.font.color.rgb = rgb(MUTED)
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        r._r.append(el)


def furniture(doc, memo):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(0.75)
    sec.top_margin = Inches(0.7)
    sec.bottom_margin = Inches(0.7)
    sec.header_distance = Inches(0.35)
    sec.footer_distance = Inches(0.35)
    hp = sec.header.paragraphs[0]
    hp.text = ""
    if BRAND["logo"]:
        hp.add_run().add_picture(BRAND["logo"], height=Inches(0.42))
    elif BRAND["firm_name"]:
        run(hp, BRAND["firm_name"], 9, NAVY, bold=True)
    run(hp, "\t" + memo.get("eyebrow", "GP underwriting memo"), 8, MUTED)
    # Word's Header style carries center (3.25in) and right (6.5in) tabs; clear them
    # so the label lands flush right against the 7.0in text edge.
    ts = hp.paragraph_format.tab_stops
    ts.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CLEAR)
    ts.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.CLEAR)
    ts.add_tab_stop(Inches(7.0), WD_TAB_ALIGNMENT.RIGHT)
    para_border_bottom(hp, RULE, 4, 6)
    fp = sec.footer.paragraphs[0]
    fp.text = ""
    who = f"{BRAND['firm_name']}  ·  " if BRAND["firm_name"] else ""
    run(fp, f"{who}{memo.get('footer', memo.get('title', ''))}, confidential      Page ", 8, MUTED)
    page_number_field(fp)


def base_styles(doc):
    st = doc.styles["Normal"]
    st.font.name = F["body"]
    st.font.size = Pt(10.5)
    st.font.color.rgb = rgb(NAVY)
    rpr = st.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(a), F["body"])
    h1 = doc.styles["Heading 1"]
    h1.font.name = F["display"]
    h1.font.color.rgb = rgb(NAVY)
    h1.font.size = Pt(15)
    h1.font.bold = False


def build(memo, out, base):
    doc = Document()
    base_styles(doc)
    furniture(doc, memo)

    p = doc.add_paragraph()
    run(p, (memo.get("prepared_for") or "").upper(), 8.5, TEAL, bold=True, spacing=24)
    spacing(p, before=6, after=4)
    p = doc.add_paragraph()
    run(p, memo["title"], 25, NAVY, font=F["display"])
    spacing(p, after=4, line=1.0)
    if memo.get("subtitle"):
        p = doc.add_paragraph()
        rich(p, memo["subtitle"], 11, INK_SOFT)
        spacing(p, after=12)

    v = memo.get("verdict")
    if v:
        add_callout(doc, v["text"], v.get("tone", "conditional"), label=v.get("label", "Verdict"))
    if memo.get("kpis"):
        add_kpis(doc, memo["kpis"])

    for s in memo.get("sections", []):
        if s.get("heading"):
            add_heading(doc, s["heading"])
        for b in s.get("blocks", []):
            k = b["type"]
            if k == "paragraph":
                add_paragraph(doc, b["text"])
            elif k == "bullets":
                add_list(doc, b["items"])
            elif k == "numbered":
                add_list(doc, b["items"], numbered=True)
            elif k == "callout":
                add_callout(doc, b["text"], b.get("tone", "info"), b.get("label"))
            elif k == "table":
                add_table(doc, b)
            elif k == "image":
                add_image(doc, b, base)
            elif k == "page_break":
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            else:
                sys.exit(f"unknown block type: {k}")

    if memo.get("disclaimer"):
        p = doc.add_paragraph()
        rich(p, memo["disclaimer"], 8, MUTED)
        spacing(p, before=12)
    doc.core_properties.author = BRAND["firm_name"] or "cre-underwriter"
    doc.core_properties.title = memo["title"]
    doc.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("memo")
    ap.add_argument("--out", required=True)
    ap.add_argument("--brand", help="optional brand JSON: firm_name, logo, primary, accent, display_font, body_font")
    a = ap.parse_args(argv)
    with open(a.memo) as f:
        memo = json.load(f)
    base = os.path.dirname(os.path.abspath(a.memo))
    if a.brand:
        with open(a.brand) as f:
            apply_brand(json.load(f), os.path.dirname(os.path.abspath(a.brand)))
    else:
        apply_brand(memo.get("brand"), base)
    for ch in (chr(0x2014), chr(0x2013)):
        if ch in json.dumps(memo, ensure_ascii=False):
            sys.exit("memo text contains an em or en dash; replace it with a comma, colon or the word to")
    build(memo, a.out, base)
    print(a.out)


if __name__ == "__main__":
    main()
