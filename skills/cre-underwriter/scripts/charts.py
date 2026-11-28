#!/usr/bin/env python3
"""Charts for GP underwriting memos (light paper, neutral palette or your own brand colors).

Usage:
    python charts.py spec.json --out-dir charts/

spec.json holds a list under "charts". Each chart has a "type" and a "file":

  price_irr  - project IRR vs purchase price, one line per case, hurdle lines,
               price markers. Keys: prices (USD), series [{name, irr: [decimals
               or null], style: "base"|"primary"|"muted"}], hurdles [decimals],
               markers [{x, label}], zones [[level, "good"|"warn"]] (status
               bands; area below the lowest level is "bad"), title, source.
  waterfall  - NOI bridge. Keys: start {label, value}, steps [{label, value}],
               end_label, title, source. Values in USD.
  hbar       - labeled comparison bars. Keys: items [{label, value,
               highlight: bool}], unit ("pct"|"usd" in K|"usd0" whole dollars), refs [{value, label}],
               title, source. Several panels: pass "panels": [ {...}, {...} ].

Optional "brand" block at the top level of spec.json (or --brand brand.json):
  {"primary": "1F2A37", "accent": "2E6B8A", "body_font": "Arial", "display_font": "Georgia"}
Fonts are used only when installed; otherwise matplotlib's default fonts are used.

Every number on a chart must come from the memo's tagged inputs or the
calculator output. Do not draw a chart from a prose claim.
"""
import argparse
import json
import os
import re
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

# Neutral default palette. A brand block overrides primary and accent.
NAVY = "#1f2a37"
TEAL = "#2e6b8a"
INK_SOFT = "#3d4b59"
MUTED = "#5b6876"
GRAY = "#8a96a3"
RULE = "#d9dee3"
WASH = "#f2f4f6"
PAPER = "#ffffff"
# Status colors: use only where the color carries a verdict (supported,
# warning, unsupported). Gray stays the neutral default.
STATUS = {"good": "#2f855a", "warn": "#c9971c", "bad": "#b83246", "neutral": GRAY}
ZONE = {"good": "#e8f4ec", "warn": "#fbf3e0", "bad": "#f8e6e9"}
STYLE = {}
FONTS = {"body": "DejaVu Sans", "display": "DejaVu Serif"}


def apply_brand(brand):
    global NAVY, TEAL
    brand = brand or {}
    for key in ("primary", "accent"):
        v = brand.get(key)
        if v and not re.match(r"^#?[0-9A-Fa-f]{6}$", str(v)):
            sys.exit(f"brand {key} must be a 6-digit hex color, got {v!r}")
    if brand.get("primary"):
        NAVY = "#" + str(brand["primary"]).lstrip("#").lower()
    if brand.get("accent"):
        TEAL = "#" + str(brand["accent"]).lstrip("#").lower()
    STYLE.update({
        "primary": dict(color=NAVY, lw=2.6, ls="-"),
        "base": dict(color=TEAL, lw=2.4, ls="-"),
        "muted": dict(color=GRAY, lw=2.0, ls=(0, (5, 3))),
    })
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for key in ("body", "display"):
        want = brand.get(f"{key}_font")
        if want and want in installed:
            FONTS[key] = want


def setup_fonts():
    family = FONTS["body"]
    plt.rcParams.update({
        "font.family": family,
        "font.size": 10.5,
        "axes.edgecolor": RULE,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": RULE,
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "figure.facecolor": PAPER,
        "axes.facecolor": PAPER,
    })
    return family


def title_block(fig, title, subtitle=None, source=None):
    fig.text(0.02, 0.965, title, fontsize=15, color=NAVY, family=FONTS["display"],
             va="top")
    if subtitle:
        fig.text(0.02, 0.905, subtitle, fontsize=10, color=MUTED, va="top")
    if source:
        fig.text(0.02, 0.02, source, fontsize=8.5, color=MUTED, va="bottom")


def usd_m(v):
    if abs(v) >= 1e6:
        return f"{v / 1e6:.1f}M"
    return f"{v / 1e3:,.1f}K" if abs(v) < 1e4 else f"{v / 1e3:,.0f}K"


def price_irr(c, path):
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.subplots_adjust(left=0.08, right=0.84, top=0.82, bottom=0.14)
    xs = [p / 1e6 for p in c["prices"]]
    for s in c["series"]:
        st = STYLE.get(s.get("style", "base"), STYLE["base"])
        pts = [(x, y * 100) for x, y in zip(xs, s["irr"]) if y is not None]
        if not pts:
            continue
        ax.plot([p[0] for p in pts], [p[1] for p in pts], **st)
        ax.annotate(s["name"], xy=pts[-1], xytext=(6, 0), textcoords="offset points",
                    color=st["color"], fontsize=10, fontweight="bold", va="center",
                    annotation_clip=False)
    for h in c.get("hurdles", []):
        ax.axhline(h * 100, color=MUTED, lw=1, ls=(0, (2, 2)))
        ax.annotate(f"{h:.0%} hurdle", xy=(xs[-1], h * 100), xytext=(0, 4),
                    textcoords="offset points", color=MUTED, fontsize=9, ha="right")
    for m in c.get("markers", []):
        x = m["x"] / 1e6
        ax.axvline(x, color=INK_SOFT, lw=0.9, ls=":")
        ax.annotate(m["label"], xy=(x, 1), xycoords=("data", "axes fraction"),
                    xytext=(3, -4), textcoords="offset points", fontsize=9,
                    color=INK_SOFT, va="top")
    # Optional status bands behind the lines, e.g. zones: [[0.15, "good"], [0.10, "warn"]]
    # shades >= 15% green, 10% to 15% amber and everything below red.
    zones = sorted(c.get("zones", []), reverse=True)
    if zones:
        ymin, ymax = ax.get_ylim()
        top = ymax
        for lvl, tone in zones:
            ax.axhspan(lvl * 100, top, color=ZONE[tone], zorder=0, lw=0)
            top = lvl * 100
        ax.axhspan(ymin, top, color=ZONE["bad"], zorder=0, lw=0)
        ax.set_ylim(ymin, ymax)
    ax.axhline(0, color=NAVY, lw=0.8)
    ax.set_xlabel("Purchase price (USD millions)")
    ax.set_ylabel("Project levered IRR before promote (%)")
    title_block(fig, c.get("title", "Project IRR vs purchase price"),
                c.get("subtitle"), c.get("source"))
    fig.savefig(path)
    plt.close(fig)


def waterfall(c, path):
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.82, bottom=0.2)
    labels = [c["start"]["label"]]
    run = c["start"]["value"]
    bars = [(0, run, NAVY, run)]
    for s in c["steps"]:
        v = s["value"]
        bottom = run if v >= 0 else run + v
        bars.append((bottom, abs(v), TEAL if v >= 0 else GRAY, v))
        labels.append(s["label"])
        run += v
    bars.append((0, run, NAVY, run))
    labels.append(c.get("end_label", "End"))
    top = max(b[0] + b[1] for b in bars)
    for i, (b, h, col, v) in enumerate(bars):
        ax.bar(i, h, bottom=b, color=col, width=0.62, edgecolor=PAPER, linewidth=1.5)
        is_total = i in (0, len(bars) - 1)
        txt = usd_m(v) if is_total else ("+" if v >= 0 else "-") + usd_m(abs(v))
        ax.text(i, b + h + top * 0.012, txt, ha="center", va="bottom", fontsize=9.5,
                color=NAVY, fontweight="bold" if is_total else "normal")
        if i < len(bars) - 1:
            lvl = b + h if (is_total or v >= 0) else b
            ax.plot([i + 0.31, i + 0.69], [lvl, lvl], color=RULE, lw=1)
    ax.set_ylim(0, top * 1.12)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels([textwrap.fill(lb, 12) for lb in labels], fontsize=9)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: usd_m(v)))
    ax.grid(axis="x", visible=False)
    title_block(fig, c.get("title", "NOI bridge"), c.get("subtitle"), c.get("source"))
    fig.savefig(path)
    plt.close(fig)


def _hbar_panel(ax, p):
    items = p["items"]
    unit = p.get("unit", "pct")
    fmts = {"pct": lambda v: f"{v:.2%}", "usd0": lambda v: f"USD {v:,.0f}"}
    fmt = fmts.get(unit, lambda v: f"USD {v / 1e3:,.0f}K")
    ys = range(len(items))
    vals = [i["value"] for i in items]
    cols = [STATUS.get(i["tone"], GRAY) if i.get("tone") else (TEAL if i.get("highlight") else GRAY) for i in items]
    ax.barh(list(ys), vals, color=cols, height=0.62, edgecolor=PAPER, linewidth=1.5)
    hi = max(vals)
    for y, v in zip(ys, vals):
        ax.text(v + hi * 0.015, y, fmt(v), va="center", fontsize=9.5, color=NAVY)
    for r in p.get("refs", []):
        ax.axvline(r["value"], color=NAVY, lw=1, ls=(0, (3, 2)))
        ax.annotate(r["label"], xy=(r["value"], 1), xycoords=("data", "axes fraction"),
                    xytext=(3, 2), textcoords="offset points", fontsize=8.5, color=NAVY)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([i["label"] for i in items], fontsize=9.5, color=NAVY)
    ax.invert_yaxis()
    ax.set_xlim(0, hi * 1.25)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        (lambda v, _: f"{v:.0%}") if unit == "pct" else
        (lambda v, _: f"{v:,.0f}") if unit == "usd0" else (lambda v, _: f"{v / 1e3:,.0f}K")))
    if p.get("panel_title"):
        ax.set_title(p["panel_title"], loc="left", fontsize=11, color=NAVY, pad=14)


def hbar(c, path):
    panels = c.get("panels") or [c]
    fig, axes = plt.subplots(1, len(panels), figsize=(10, 5.6), dpi=200)
    if len(panels) == 1:
        axes = [axes]
    # Leave room for the longest bar label so it is never clipped.
    longest = max(len(i["label"]) for p in panels for i in p["items"])
    left = 0.2 if len(panels) > 1 else min(0.45, max(0.2, 0.0085 * longest + 0.04))
    fig.subplots_adjust(left=left, right=0.95, top=0.76, bottom=0.12, wspace=0.75)
    for ax, p in zip(axes, panels):
        _hbar_panel(ax, p)
    title_block(fig, c.get("title", "Comparison"), c.get("subtitle"), c.get("source"))
    fig.savefig(path)
    plt.close(fig)


BUILDERS = {"price_irr": price_irr, "waterfall": waterfall, "hbar": hbar}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--brand", help="optional brand JSON: primary, accent, body_font, display_font")
    a = ap.parse_args(argv)
    with open(a.spec) as f:
        spec = json.load(f)
    brand = spec.get("brand")
    if a.brand:
        with open(a.brand) as f:
            brand = json.load(f)
    apply_brand(brand)
    os.makedirs(a.out_dir, exist_ok=True)
    setup_fonts()
    for c in spec["charts"]:
        if c["type"] not in BUILDERS:
            sys.exit(f"unknown chart type: {c['type']}")
        for ch in (chr(0x2014), chr(0x2013)):
            if ch in json.dumps(c, ensure_ascii=False):
                sys.exit(f"chart {c.get('file')} text contains an em or en dash")
        path = os.path.join(a.out_dir, c["file"])
        BUILDERS[c["type"]](c, path)
        print(path)


if __name__ == "__main__":
    main()
