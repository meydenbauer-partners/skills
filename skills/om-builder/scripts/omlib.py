"""Shared helpers for the om-builder scripts. Python 3 standard library only.

Reads the frozen export (results.csv), the sponsor profile (om-builder-profile.md) and the
copy file (content.json). Formats figures for display. Never computes a figure for print:
a figure that is missing or flagged in the export becomes a bracketed placeholder.
"""

import csv
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import os
import re

FIELDS = ["id", "value", "unit", "period", "basis", "source", "recomputed", "notes"]
BASES = ("actual", "trailing", "pro forma", "projected")
DASHES = (chr(0x2014), chr(0x2013))  # em dash, en dash
TOKEN = re.compile(r"\{\{fig:([A-Za-z0-9_.\-]+)(?:\|([a-z_]+))?\}\}")
COUNSEL = "[COUNSEL TEXT: upload the counsel-approved disclaimer; this skill does not write legal text]"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_value(text):
    if text is None:
        return None
    s = str(text).strip()
    if s == "":
        return None
    try:
        return float(s) if any(c in s for c in ".eE") else int(s)
    except ValueError:
        return s


def row_state(row):
    """Return the evidence state that blocks printing, or None when the row may print."""
    if row is None:
        return "SPONSOR-DATA"
    notes = row.get("notes") or ""
    source = (row.get("source") or "").strip()
    if row.get("value") is None or "MISSING:" in notes:
        return "SPONSOR-DATA"
    if "CONFLICT:" in notes:
        return "CONFLICTED"
    carried = re.findall(r"INPUT-STATE: (SPONSOR-DATA|CONFLICTED|UNVERIFIED) from", notes)
    if carried:
        for st in ("SPONSOR-DATA", "CONFLICTED", "UNVERIFIED"):
            if st in carried:
                return st
    if source == "" or source.upper() == "UNSOURCED" or source.endswith("cell not cited"):
        return "UNVERIFIED"
    return None


def load_results(path):
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in FIELDS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}; see references/underwriter-export-contract.md")
        for r in reader:
            r = dict(r)
            if (r.get("unit") or "").strip().lower() == "text":
                v = r.get("value")
                r["value"] = v if v is not None and v.strip() != "" else None  # names and ids keep their exact text
            else:
                r["value"] = parse_value(r.get("value"))
            r["recomputed"] = parse_value(r.get("recomputed"))
            if r["id"] in rows:
                raise ValueError(f"{path}: duplicate figure id {r['id']}")
            rows[r["id"]] = r
    return rows


def load_profile(path):
    """Read the JSON block inside om-builder-profile.md."""
    if not path or not os.path.exists(path):
        raise ValueError(f"profile not found: {path}. Run the First run to create om-builder-profile.md")
    text = open(path, encoding="utf-8").read()
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if not m:
        raise ValueError(f"{path}: no ```json block found; see references/sponsors/sponsor-profile-template.md")
    prof = json.loads(m.group(1))
    prof["_dir"] = os.path.dirname(os.path.abspath(path))
    return prof


def profile_path(prof, rel):
    if not rel:
        return None
    p = rel if os.path.isabs(rel) else os.path.join(prof.get("_dir", "."), rel)
    return p if os.path.exists(p) else None


def display(prof):
    d = {"currency_symbol": "$", "currency_decimals": 0, "percent_decimals": None,
         "multiple_decimals": 2, "thousands_separator": ","}
    d.update(prof.get("display") or {})
    return d


def _round(x, d):
    """Round half up (6.25 -> 6.3), not half to even, and format with d places."""
    q = Decimal(1).scaleb(-d)
    return f"{Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP):f}"


def _trim(x):
    s = f"{x:.10f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def fmt(row, kind, disp):
    v = row["value"]
    unit = (row.get("unit") or "").lower()
    if kind is None:
        if isinstance(v, str):
            kind = "text"
        elif unit.startswith("usd"):
            kind = "usd"
        elif unit.startswith("fraction"):
            kind = "pct"
        elif unit == "x":
            kind = "x"
        elif unit == "year":
            kind = "year"
        else:
            kind = "number"
    if isinstance(v, str) or kind == "text":
        return str(v)
    sep = disp.get("thousands_separator", ",")
    if kind == "usd":
        d = int(disp.get("currency_decimals") or 0)
        s = f"{Decimal(_round(abs(v), d)):,}".replace(",", sep)
        return ("-" if v < 0 else "") + f"{disp.get('currency_symbol', '$')}{s}"
    if kind == "pct":
        p = v * 100
        d = disp.get("percent_decimals")
        return (_trim(p) if d is None or d == "exact" else _round(p, int(d))) + "%"
    if kind == "x":
        d = disp.get("multiple_decimals")
        return (_trim(v) if d is None or d == "exact" else _round(v, int(d))) + "x"
    if kind == "int":
        return f"{round(v):,}".replace(",", sep)
    if kind == "years":
        return _trim(v)
    if kind == "year":
        return str(int(v))
    return f"{v:,}".replace(",", sep) if isinstance(v, int) else _trim(v)


class Binder:
    """Resolves figure ids against the export and records every placeholder it prints."""

    def __init__(self, results, prof):
        self.results = results
        self.disp = display(prof)
        self.used = []
        self.placeholders = []
        self.rounded = []

    def figure(self, fid, kind=None, page="?"):
        row = self.results.get(fid)
        state = row_state(row)
        if state:
            self.placeholders.append({"page": page, "id": fid, "state": state,
                                      "in_export": row is not None})
            return f"[{state}: {fid}]", False
        shown = fmt(row, kind, self.disp)
        self.used.append({"page": page, "id": fid, "value": row["value"], "shown": shown, "source": row["source"]})
        exact = fmt(row, kind, dict(self.disp, percent_decimals=None, multiple_decimals=None))
        def numeric(t):
            m = re.search(r"-?[\d,]*\.?\d+", t)
            return Decimal(m.group(0).replace(",", "")) if m else None
        if isinstance(row["value"], float) and kind not in ("usd", "int", "year") and numeric(shown) != numeric(exact):
            self.rounded.append({"page": page, "id": fid, "shown": shown, "exact": exact})
        return shown, True

    def text(self, s, page="?"):
        """Replace {{fig:id|kind}} tokens. Returns a list of (text, ok) pieces."""
        out, last = [], 0
        for m in TOKEN.finditer(s or ""):
            if m.start() > last:
                out.append((s[last:m.start()], True))
            out.append(self.figure(m.group(1), m.group(2), page))
            last = m.end()
        if last < len(s or ""):
            out.append((s[last:], True))
        return out

    def plain(self, s, page="?"):
        return "".join(t for t, _ in self.text(s, page))


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(a, b, t):
    ra, rb = hex_rgb(a), hex_rgb(b)
    return "#" + "".join(f"{round((x * (1 - t) + y * t) * 255):02X}" for x, y in zip(ra, rb))


def contrast(a, b):
    def lum(c):
        r, g, bl = (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in hex_rgb(c))
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def tokens(prof):
    c = {"primary": "#1F3A5F", "secondary": "#2E5A88", "accent": "#C8A96A",
         "paper": "#FFFFFF", "ink": "#1B1F24", "muted": "#5B6470"}
    for k, v in (prof.get("colors") or {}).items():
        if v and str(v).strip():
            if not re.fullmatch(r"#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})", str(v).strip()):
                raise ValueError(f"profile color {k}={v!r} is not a hex value such as #1F3A5F")
            c[k] = "#" + str(v).strip().lstrip("#")
    f = {"heading": "Georgia, 'Times New Roman', serif",
         "body": "'Helvetica Neue', Helvetica, Arial, sans-serif"}
    f.update({k: v for k, v in (prof.get("fonts") or {}).items() if v and str(v).strip()})
    return c, f


def contrast_report(colors):
    pairs = [("ink", "paper", 4.5, "body text"), ("muted", "paper", 4.5, "captions"),
             ("paper", "primary", 4.5, "text on dark pages"), ("accent", "primary", 3.0, "accent on dark pages"),
             ("primary", "paper", 3.0, "headings on light pages")]
    out = []
    for fg, bg, need, use in pairs:
        r = contrast(colors[fg], colors[bg])
        out.append({"pair": f"{fg} on {bg}", "use": use, "ratio": round(r, 2), "need": need, "pass": r >= need})
    return out


def dash_hits(obj, path=""):
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            hits += dash_hits(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += dash_hits(v, f"{path}[{i}]")
    elif isinstance(obj, str) and any(d in obj for d in DASHES):
        hits.append(path)
    return hits


NUMBER = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?%?x?(?![\w])")
# Numerals that label things rather than state figures ("Year 1", "Tier 2", "T-12", "2 bed").
LABEL = re.compile(r"\b(?:years?|tier|phase|class|building|page|month|round|q[1-4])\s*\d+\b|\bt-?12\b|"
                   r"\b\d+\s*(?:bed|bd|br|bedroom|bath|ba)s?\b", re.I)


def typed_numbers(s, page):
    """Digits typed outside a figure token: each must be bound to the export or marked not_a_figure."""
    s = s or ""
    return [{"page": page, "text": m.group(0), "in": s[:80]}
            for m in NUMBER.finditer(LABEL.sub("", TOKEN.sub("", s)))]


def reconcile(rows):
    """Re-run the export's cross-checks and input propagation on rows a builder loaded.

    Works in memory only; the frozen export on disk is never changed."""
    import om_export  # same scripts folder; imported here to avoid a cycle
    om_export.cross_check(rows)
    om_export.propagate_inputs(rows)
    return rows


def counsel_paragraphs(text):
    """Split counsel's disclaimer into paragraphs, word for word.

    Only Markdown heading markers ("# ") are removed; the heading text and every line under it stay."""
    out = []
    for para in re.split(r"\n\s*\n", text or ""):
        lines = [re.sub(r"^\s{0,3}#{1,6}\s+", "", ln).rstrip() for ln in para.splitlines()]
        para = "\n".join(ln for ln in lines if ln.strip()).strip()
        if para:
            out.append(para)
    return out
