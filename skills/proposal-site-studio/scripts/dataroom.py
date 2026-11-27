#!/usr/bin/env python3
"""Render a post-call deal data room from dataroom.json (schema: references/dataroom-schema.md).

    python3 dataroom.py dataroom.json --out site/dataroom/index.html [--seller seller.json] [--logo URL]

The header shows --logo (https:// or site-relative) or, without it, the seller's company name.

Stdlib only. Static output, no build step. Fails on em/en dashes, unsafe links,
and opportunities without sources.
"""
import argparse, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets', 'postcall')
E = lambda s: html.escape(str(s), quote=True)
SRC = re.compile(r'\{src:([^|}]+)\|([^}]+)\}')
SID = re.compile(r'[a-z0-9][a-z0-9-]*')


def safe_href(u):
    u = str(u)
    if u.startswith('//') or not u.startswith(('https://', '/', '#', 'mailto:')):
        sys.exit(f'Unsafe or relative link (external links must be https://): {u!r}')
    return E(u)


def rich(s):
    """Escape text, then turn {src:URL|Label} into links."""
    out, last = [], 0
    s = str(s)
    for m in SRC.finditer(s):
        out.append(E(s[last:m.start()]))
        out.append(f'<a href="{safe_href(m.group(1))}" target="_blank" rel="noopener">{E(m.group(2))}</a>')
        last = m.end()
    out.append(E(s[last:]))
    return ''.join(out)


def cell(c):
    if isinstance(c, dict):
        t = rich(c.get('text', ''))
        if c.get('href'):
            ext = '' if str(c['href']).startswith(('/', '#')) else ' target="_blank" rel="noopener"'
            t = f'<a href="{safe_href(c["href"])}"{ext}>{t}</a>'
        if c.get('chip'):
            t = f'<span class="chip {E(c["chip"])}">{t}</span>'
        if c.get('heat'):
            t = f'<span class="heat {E(c["heat"])}">{t}</span>'
        if c.get('tag'):
            t = f'<span class="tag">{t}</span>'
        if c.get('bold'):
            t = f'<b>{t}</b>'
        return t
    return rich(c)


def table(t):
    head = ''.join(f'<th>{E(c)}</th>' for c in t['columns'])
    body = ''.join('<tr>' + ''.join(f'<td>{cell(c)}</td>' for c in r) + '</tr>' for r in t['rows'])
    out = ''
    if t.get('title'):
        out += f'<h3>{E(t["title"])}</h3>'
    out += f'<div class="tw"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    if t.get('note'):
        out += f'<p class="note">{rich(t["note"])}</p>'
    return out


def chart(c):
    X0, X1, Y0, Y1 = 48, 624, 16, 264
    sx = lambda x: X0 + (x - c['x_min']) / (c['x_max'] - c['x_min']) * (X1 - X0)
    sy = lambda y: Y1 - (max(min(y, c['y_max']), c['y_min']) - c['y_min']) / (c['y_max'] - c['y_min']) * (Y1 - Y0)
    p = [f'<svg viewBox="0 0 640 300" role="img" aria-label="{E(c.get("aria", "Chart"))}" class="chart">']
    for t in c.get('y_ticks', []):
        y = sy(t['v'])
        p.append(f'<line x1="{X0}" x2="{X1}" y1="{y:.1f}" y2="{y:.1f}" stroke="rgba(255,255,255,.10)"/><text x="40" y="{y+4:.1f}" text-anchor="end">{E(t["label"])}</text>')
    for h in c.get('hlines', []):
        y = sy(h['y'])
        p.append(f'<line x1="{X0}" x2="{X1}" y1="{y:.1f}" y2="{y:.1f}" stroke="#C9B17A" stroke-dasharray="3 3"/><text x="{X1}" y="{y-5:.1f}" text-anchor="end" fill="#C9B17A">{E(h["label"])}</text>')
    for v in c.get('vlines', []):
        x = sx(v['x'])
        p.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y0}" y2="{Y1}" stroke="rgba(255,255,255,.35)"/><text x="{x+4:.1f}" y="28" fill="#e8eded">{E(v["label"])}</text>')
    legend = []
    for s in c['series']:
        pts = ' '.join(f'{sx(x):.1f},{sy(y):.1f}' for x, y in s['points'] if y is not None)
        col = s.get('color', '#ffffff')
        p.append(f'<polyline fill="none" stroke="{E(col)}" stroke-width="2.2" stroke-dasharray="{E(s.get("dash", ""))}" points="{pts}"/>')
        legend.append(f'<span><i style="background:{E(col)}"></i>{E(s["name"])}</span>')
    for t in c.get('x_ticks', []):
        p.append(f'<text x="{sx(t["v"]):.1f}" y="288" text-anchor="middle">{E(t["label"])}</text>')
    p.append('</svg>')
    return ''.join(p) + f'<div class="legend">{"".join(legend)}</div>'


def m_lead(m):
    v = m.get('verdict')
    out = f'<p class="lede">{rich(m["lede"])}</p>'
    if v:
        out += f'<div class="verdict"><b>{E(v["label"])}</b> {rich(v["text"])}</div>'
    if m.get('kpis'):
        out += '<div class="tiles">' + ''.join(
            f'<div class="tile"><div class="v">{E(k["value"])}</div><div class="l">{E(k["label"])}</div><div class="c">{E(k.get("note", ""))}</div></div>'
            for k in m['kpis']) + '</div>'
    return out, 'h1'


def m_memos(m):
    cards = []
    for it in m['items']:
        gid = re.sub(r'[^A-Za-z0-9_-]', '', it['gdoc_id'])
        cards.append(
            f'<a class="memo {"primary" if it.get("primary") else ""}" href="https://docs.google.com/document/d/{gid}/view" target="_blank" rel="noopener">'
            '<div class="pv" aria-hidden="true"><div class="sheet"><i class="l1"></i><i class="l2"></i><i></i><i></i><i class="s"></i><i></i><i></i><i class="s"></i><i></i></div>'
            f'<iframe src="https://docs.google.com/document/d/{gid}/preview" loading="lazy" tabindex="-1" title="Preview"></iframe></div>'
            f'<div class="mb"><span class="ex-tag">Google Doc, public link</span><span class="ex-title">{E(it["title"])}</span>'
            f'<span class="ex-desc">{rich(it["desc"])}</span><span class="ex-cta">{E(it.get("cta", "Open the memo"))}</span></div></a>')
    return f'<p class="lede">{rich(m.get("lede", ""))}</p><div class="memos">{"".join(cards)}</div>', 'h2'


def m_analysis(m):
    out = f'<p class="lede">{rich(m.get("lede", ""))}</p><div class="uwgrid">'
    if m.get('chart'):
        out += f'<div>{chart(m["chart"])}</div>'
    tabs = m.get('tables', [])
    if tabs:
        out += f'<div>{table(tabs[0])}</div>'
    out += '</div>' + ''.join(table(t) for t in tabs[1:])
    if m.get('note'):
        out += f'<p class="note">{rich(m["note"])}</p>'
    return out, 'h2'


def m_tables(m):
    out = f'<p class="lede">{rich(m["lede"])}</p>' if m.get('lede') else ''
    items = m['items']
    if m.get('layout') == 'two':
        for i in range(0, len(items), 2):
            out += '<div class="grid2">' + ''.join(f'<div>{table(t)}</div>' for t in items[i:i + 2]) + '</div>'
    else:
        out += ''.join(table(t) for t in items)
    return out, 'h2'


def m_opportunities(m, sid):
    cards = []
    for i, L in enumerate(m['items'], 1):
        if not L.get('sources'):
            sys.exit(f'Opportunity "{L.get("name")}" has no sources')
        facts = ''.join(f'<div><dt>{E(a)}</dt><dd>{rich(b)}</dd></div>' for a, b in L['facts'])
        flags = ''.join(f'<li>{rich(f)}</li>' for f in L.get('flags', []))
        srcs = ' '.join(f'<a href="{safe_href(u)}" target="_blank" rel="noopener">{E(t)}</a>' for t, u in L['sources'])
        media = (f'<div class="lead-media"><img src="{safe_href(L["photo"])}" alt="{E(L["name"])}" loading="lazy"><span class="rank">Lead {i}</span></div>'
                 if L.get('photo') else '')
        chips = ''.join(f'<span class="chip {c}">{E(t)}</span>' for c, t in
                        (('ca', L.get('signal', '')), ('pub', L.get('controller', '')), ('own', f'Fit {L["fit"]}' if L.get('fit') else '')) if t)
        cards.append(
            f'<article class="lead{"" if media else " no-media"}" id="{sid}-{i}">{media}'
            f'<div class="lead-body"><div class="lead-head"><h3>{E(L["name"])}</h3><p class="addr">{rich(L.get("address", ""))}</p>'
            f'<div class="chips">{chips}</div></div><dl class="facts">{facts}</dl><p class="why">{rich(L["why"])}</p>'
            f'<ul class="flags">{flags}</ul><p class="next"><b>Next step:</b> {rich(L["next"])}</p><p class="src">{srcs}</p></div></article>')
    return f'<p class="lede">{rich(m.get("lede", ""))}</p>{"".join(cards)}', 'h2'


def m_method(m):
    return f'<p class="lede">{rich(m["lede"])}</p><p class="note">{rich(m.get("note", ""))}</p>', 'h2'


def render(d, logo, seller_name=''):
    groups, order, body = {}, [], []
    for s in d['sections']:
        t, sid = s['type'], str(s['id'])
        if not SID.fullmatch(sid):
            sys.exit(f'Section id must be lowercase letters, digits and hyphens: {sid!r}')
        fn = {'lead': m_lead, 'memos': m_memos, 'analysis': m_analysis, 'tables': m_tables, 'method': m_method}.get(t)
        if t == 'opportunities':
            inner, h = m_opportunities(s, sid)
        elif fn:
            inner, h = fn(s)
        else:
            sys.exit(f'Unknown section type {t!r}')
        g = s.get('group', 'Reference')
        if g not in groups:
            groups[g] = []; order.append(g)
        cnt = f'<span class="n">{E(s["count"])}</span>' if s.get('count') is not None else ''
        sub = ''
        if t == 'opportunities':
            sub = '<div class="sub">' + ''.join(
                f'<a href="#{sid}-{i}"><span>{E(L.get("short", L["name"]))}</span><span class="n">{E(L.get("units", ""))}</span></a>'
                for i, L in enumerate(s['items'], 1)) + '</div>'
        groups[g].append(f'<a href="#{sid}"><span>{E(s.get("nav", s["title"]))}</span>{cnt}</a>{sub}')
        path = E(s.get('path', g))
        body.append(f'<section id="{sid}"><p class="path">{path}</p><{h}>{E(s["title"])}</{h}>{inner}</section>')
    meta, client = d['meta'], d['client']
    back = safe_href(meta.get('back_href', '/'))
    nav = ''.join(f'<div class="grp"><p>{E(g)}</p>{"".join(groups[g])}</div>' for g in order)
    nav += f'<div class="grp"><p>Back</p><a href="{back}"><span>{E(meta.get("back_label", "Back to the brief"))}</span></a></div>'
    css = open(os.path.join(ASSETS, 'dataroom.css')).read()
    mark = (f'<img src="{safe_href(logo)}" alt="{E(seller_name or "Seller logo")}" width="128" height="27">' if logo
            else E(seller_name or 'Home'))
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive">
<title>{E(meta["title"])}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>{css}</style></head><body>
<header class="top"><div class="brand"><a href="{back}"{' class="logo-text"' if not logo else ''}>{mark}</a>
<div class="room">{E(meta.get("room_label", "Data room"))}<small>Prepared for {E(client["name"])}</small></div></div>
<div class="meta"><span class="lock">Private link, not indexed</span><br>Updated {E(meta["updated"])}</div></header>
<div class="shell"><nav class="tree" aria-label="Data room folders">{nav}
<p class="foot">{rich(meta["foot"])}</p></nav>
<main>
{chr(10).join(body)}
<a class="backlink" href="{back}">{E(meta.get("back_label", "Back to the brief"))}</a>
</main></div></body></html>'''


def never_recommend(out, seller_path):
    """Fail if a seller never_recommend term appears in visible text (URLs are ignored)."""
    if not seller_path:
        return
    terms = json.load(open(seller_path)).get('never_recommend', [])
    text = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', out, flags=re.S)
    text = html.unescape(re.sub(r'<[^>]+>', ' ', text))
    hits = [t for t in terms if re.search(r'\b' + re.escape(t) + r'\b', text, re.I)]
    if hits:
        sys.exit('Seller never_recommend terms in client copy: ' + ', '.join(hits))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('data'); ap.add_argument('--out', required=True); ap.add_argument('--logo', help='seller logo for the header (https:// or site-relative); default: the seller company name as text')
    ap.add_argument('--seller', help='seller.json; the build fails if a never_recommend term appears in page text')
    a = ap.parse_args()
    data = json.load(open(a.data))
    text = json.dumps(data, ensure_ascii=False)
    if chr(0x2014) in text or chr(0x2013) in text:
        sys.exit('Em or en dash found in the data file. Rewrite those lines.')
    seller = json.load(open(a.seller)) if a.seller else {}
    out = render(data, a.logo, seller.get('company', ''))
    never_recommend(out, a.seller)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w').write(out)
    print(f'wrote {a.out} ({len(out.encode()):,} bytes)')


if __name__ == '__main__':
    main()
