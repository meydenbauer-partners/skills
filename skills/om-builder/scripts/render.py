#!/usr/bin/env python3
"""Print build/om.html to PDF with headless Chrome, render each page to PNG, and run the
technical checks (page count, selectable text, embedded fonts, flattened pages, file size).

    python3 render.py --html build/om.html --out build/ [--expect-pages 12] [--budget-mb 15]

Finds Chrome or Chromium on PATH, in CHROME_PATH, or in the Playwright and Puppeteer caches.
PNGs come from pdftoppm or pypdfium2; text and font checks from pypdf or pdftotext, whichever
is installed. Anything it cannot check is listed under "not_checked", never reported as passed.

Exit codes: 0 rendered and every check passed. 1 could not render (no Chrome: open om.html in a
browser and print to PDF, landscape, no margins, background graphics on; visual QA is then
provisional). 2 rendered with a failed check.
"""

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"]
CACHES = ["~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome", "~/.cache/puppeteer/chrome/*/chrome-linux64/chrome",
          "/opt/pw-browsers/chromium-*/chrome-linux*/chrome",
          "~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
          "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          "C:/Program Files/Google/Chrome/Application/chrome.exe"]


def find_chrome():
    if os.environ.get("CHROME_PATH") and os.path.exists(os.environ["CHROME_PATH"]):
        return os.environ["CHROME_PATH"]
    for n in NAMES:
        p = shutil.which(n)
        if p:
            return p
    for pat in CACHES:
        hits = sorted(glob.glob(os.path.expanduser(pat)))
        if hits:
            return hits[-1]
    return None


def to_pdf(chrome, html_path, pdf_path):
    url = "file://" + os.path.abspath(html_path)
    cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
           "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
           f"--print-to-pdf={os.path.abspath(pdf_path)}", url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return r.returncode == 0 and os.path.exists(pdf_path), (r.stderr or "")[-400:]


def to_png(pdf_path, out_dir, dpi):
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "page-*.png")):
        os.remove(old)
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), pdf_path, os.path.join(out_dir, "page")], check=True)
        files = sorted(glob.glob(os.path.join(out_dir, "page-*.png")))
        for i, f in enumerate(files, 1):  # pdftoppm pads by page count; normalize to page-01.png
            os.replace(f, os.path.join(out_dir, f"page-{i:02d}.png"))
        return sorted(glob.glob(os.path.join(out_dir, "page-*.png"))), "pdftoppm"
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return [], None
    doc = pdfium.PdfDocument(pdf_path)
    files = []
    for i in range(len(doc)):
        f = os.path.join(out_dir, f"page-{i + 1:02d}.png")
        doc[i].render(scale=dpi / 72).to_pil().save(f)
        files.append(f)
    return files, "pypdfium2"


def pdf_facts(pdf_path):
    try:
        from pypdf import PdfReader
    except ImportError:
        PdfReader = None
    if PdfReader:
        rd = PdfReader(pdf_path)
        pages, fonts, embedded = [], set(), True
        for pg in rd.pages:
            text = pg.extract_text() or ""
            res = pg.get("/Resources") or {}
            fdict = res.get("/Font") or {}
            imgs = len((res.get("/XObject") or {}))
            for f in fdict.values():
                f = f.get_object()
                name = str(f.get("/BaseFont", "?"))
                fonts.add(name)
                desc = f.get("/FontDescriptor")
                if desc is None and "/DescendantFonts" in f:
                    desc = f["/DescendantFonts"][0].get_object().get("/FontDescriptor")
                desc = desc.get_object() if desc is not None else {}
                if not any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3")) and "Type3" not in str(f.get("/Subtype")):
                    embedded = False
            pages.append({"text_chars": len(text.strip()), "images": imgs, "fonts": len(fdict)})
        return {"tool": "pypdf", "pages": pages, "fonts": sorted(fonts), "fonts_embedded": embedded}
    if shutil.which("pdftotext"):
        out = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True, text=True).stdout
        chunks = out.split("\f")
        return {"tool": "pdftotext", "pages": [{"text_chars": len(c.strip())} for c in chunks if c is not chunks[-1] or c.strip()],
                "fonts": None, "fonts_embedded": None}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expect-pages", type=int)
    ap.add_argument("--budget-mb", type=float, default=15.0)
    ap.add_argument("--dpi", type=int, default=80)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    chrome = find_chrome()
    if not chrome:
        print("NO CHROME: open om.html in a browser and print to PDF (landscape, no margins, background graphics on). "
              "Visual QA is provisional until the pages are rendered.")
        return 1
    pdf = os.path.join(a.out, "om.pdf")
    if os.path.exists(pdf):
        os.remove(pdf)
    ok, err = to_pdf(chrome, a.html, pdf)
    if not ok:
        print(f"RENDER FAILED with {chrome}: {err}")
        return 1
    rep = {"pdf": pdf, "chrome": chrome, "size_bytes": os.path.getsize(pdf), "checks": [], "not_checked": []}
    if os.path.getmtime(pdf) < os.path.getmtime(a.html):
        rep["checks"].append({"check": "PDF newer than HTML", "pass": False})
    else:
        rep["checks"].append({"check": "PDF newer than HTML", "pass": True})
    pngs, tool = to_png(pdf, os.path.join(a.out, "pages"), a.dpi)
    rep["png"] = pngs
    if not pngs:
        rep["not_checked"].append("page images (install poppler or pypdfium2); look at the PDF itself")
    facts = pdf_facts(pdf)
    if facts:
        rep["pdf_tool"] = facts["tool"]
        n = len(facts["pages"])
        rep["page_count"] = n
        if a.expect_pages:
            rep["checks"].append({"check": f"page count {n} equals {a.expect_pages}", "pass": n == a.expect_pages})
        flat = [i + 1 for i, p in enumerate(facts["pages"]) if p["text_chars"] < 15]
        rep["checks"].append({"check": "every page has selectable text (no flattened page)", "pass": not flat,
                              "pages": flat})
        if facts["fonts_embedded"] is None:
            rep["not_checked"].append("font embedding (install pypdf)")
        else:
            rep["fonts"] = facts["fonts"]
            rep["checks"].append({"check": "fonts embedded", "pass": facts["fonts_embedded"]})
    else:
        rep["not_checked"].append("text, page count and fonts (install pypdf or poppler)")
    mb = rep["size_bytes"] / 1e6
    rep["checks"].append({"check": f"file size {mb:.1f} MB within {a.budget_mb} MB", "pass": mb <= a.budget_mb})
    json.dump(rep, open(os.path.join(a.out, "render-report.json"), "w"), indent=2)
    for c in rep["checks"]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"] + (f" {c['pages']}" if c.get("pages") else ""))
    for nc in rep["not_checked"]:
        print("NOT CHECKED " + nc)
    print(f"PDF {pdf}; {len(pngs)} page images in {os.path.join(a.out, 'pages')}")
    return 0 if all(c["pass"] for c in rep["checks"]) else 2


if __name__ == "__main__":
    sys.exit(main())
