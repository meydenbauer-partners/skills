#!/usr/bin/env python3
"""Render a post-call brief page from brief.json (schema: references/brief-schema.md).

    python3 brief.py brief.json --out site/index.html [--brand client-brand.json] [--seller seller.json] [--logo URL]

The page: hero with a data room teaser, call recap, "pick a starting point"
cards (live data room preview + image cards), then modules in order. Sections
marked "theme": "client" wear the client's colours and fonts (from --brand,
the brand.json written by intake.py); everything else is the seller's dark theme.
The header shows --logo (https:// or site-relative) or, without it, the seller's company name.
Stdlib only. Fails on em/en dashes and unsafe links.
"""
import argparse, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets', 'postcall')
E = lambda s: html.escape(str(s), quote=True)
SRC = re.compile(r'\{src:([^|}]+)\|([^}]+)\}')


def href(u):
    u = str(u)
    if u.startswith('//') or not u.startswith(('https://', '/', '#', 'mailto:')):
        sys.exit(f'Unsafe or relative link (external links must be https://): {u!r}')
    return E(u)


def ext(u):
    return '' if str(u).startswith(('/', '#', 'mailto:')) else ' target="_blank" rel="noopener"'


def rich(s):
    out, last, s = [], 0, str(s)
    for m in SRC.finditer(s):
        out.append(E(s[last:m.start()]))
        out.append(f'<a href="{href(m.group(1))}"{ext(m.group(1))}>{E(m.group(2))}</a>')
        last = m.end()
    out.append(E(s[last:]))
    return ''.join(out)


def paras(items, cls=''):
    c = f' class="{cls}"' if cls else ''
    return ''.join(f'<p{c}>{rich(p)}</p>' for p in (items if isinstance(items, list) else [items]) if p)


def split(title, lead=None, more=None):
    right = (f'<p class="lead">{rich(lead)}</p>' if lead else '') + (paras(more, 'muted') if more else '')
    return f'<div class="split"><div><h2>{E(title)}</h2></div><div>{right}</div></div>'


XP = '<span class="xp" aria-hidden="true"><em class="xp-o">Expand</em><em class="xp-c">Collapse</em><i></i></span>'


def accordion(it):
    body = ''
    if it.get('source') or it.get('decision'):
        body += '<div class="case-grid">'
        if it.get('source'):
            body += f'<div><h4>Source</h4><p>{rich(it["source"])}</p></div>'
        if it.get('decision'):
            body += f'<div><h4>Decision</h4><p>{rich(it["decision"])}</p></div>'
        body += '</div>'
    if it.get('body'):
        body += paras(it['body'])
    if it.get('items'):
        body += '<ul>' + ''.join(f'<li>{rich(x)}</li>' for x in it['items']) + '</ul>'
    if it.get('table'):
        body += table(it['table'])
    if it.get('next'):
        body += f'<p class="decision"><b>Next:</b> {rich(it["next"])}</p>'
    op = ' open' if it.get('open') else ''
    return (f'<details{op}><summary><span><strong>{E(it["title"])}</strong><small>{E(it.get("sub", ""))}</small></span>{XP}</summary>'
            f'<div class="detail">{body}</div></details>')


def cell(c):
    if isinstance(c, dict):
        t = rich(c.get('text', ''))
        return f'<a href="{href(c["href"])}"{ext(c["href"])}>{t}</a>' if c.get('href') else t
    return rich(c)


def table(t):
    head = ''.join(f'<th>{E(c)}</th>' for c in t['columns'])
    body = ''.join('<tr>' + ''.join(f'<td>{cell(c)}</td>' for c in r) + '</tr>' for r in t['rows'])
    return f'<div class="table-wrap"><table class="portfolio"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def link_cards(items, wrap='examples'):
    out = []
    for it in items:
        cls = 'example primary' if it.get('primary') else 'example'
        desc = f'<span class="ex-desc">{rich(it["desc"])}</span>' if it.get('desc') else ''
        out.append(f'<a class="{cls}" href="{href(it["href"])}"{ext(it["href"])}><span class="ex-tag">{E(it.get("tag", ""))}</span>'
                   f'<span class="ex-title">{E(it["title"])}</span>{desc}<span class="ex-cta">{E(it.get("cta", "Open"))}</span></a>')
    return f'<div class="{wrap}">{"".join(out)}</div>'


# ---------------- modules
def s_prose(s):
    return split(s['title'], s.get('lead'), s.get('body'))


def s_cols(s):
    cols = []
    for c in s['cols']:
        who = f'<p class="who">{E(c["who"])}<span>{E(c.get("who_role", ""))}</span></p>' if c.get('who') else ''
        pre = f'<p class="days">{E(c["pre"])}</p>' if c.get('pre') else ''
        txt = paras(c['text']) if c.get('text') else ''
        lst = ('<ul>' + ''.join(f'<li>{rich(x)}</li>' for x in c['items']) + '</ul>') if c.get('items') else ''
        cols.append(f'<div>{who}{pre}<h3>{E(c["title"])}</h3>{txt}{lst}</div>')
    cls = 'cols ' + s.get('style', '')
    head = split(s['title'], s.get('lead'), s.get('body')) if s.get('lead') or s.get('body') else f'<h2>{E(s["title"])}</h2>'
    after = f'<p class="staffing">{rich(s["callout"])}</p>' if s.get('callout') else ''
    return head + f'<div class="{cls.strip()}">{"".join(cols)}</div>' + after + (f'<p class="note">{rich(s["note"])}</p>' if s.get('note') else '')


def s_accordion(s):
    return (split(s['title'], s.get('lead')) + ''.join(accordion(i) for i in s['items']) +
            (f'<p class="note">{rich(s["note"])}</p>' if s.get('note') else ''))


def s_cards(s):
    out = split(s['title'], s.get('lead')) + link_cards(s['items'])
    if s.get('callout'):
        out += f'<p class="decision">{rich(s["callout"])}</p>'
    return out


def s_table(s):
    out = split(s['title'], s.get('lead')) + table(s)
    if s.get('note'):
        out += f'<p class="evidence">{rich(s["note"])}</p>'
    return out


def s_gallery(s):
    figs = ''.join(f'<figure class="prop"><img src="{href(i["img"])}" alt="{E(i["title"])}" loading="lazy"><figcaption><strong>{E(i["title"])}</strong><span>{E(i.get("sub", ""))}</span></figcaption></figure>' for i in s['items'])
    out = split(s['title'], s.get('lead')) + f'<div class="props">{figs}</div>'
    if s.get('summary'):
        out += f'<p class="prop-sum">{rich(s["summary"])}</p>'
    if s.get('more'):
        out += accordion(s['more'])
    if s.get('note'):
        out += f'<p class="evidence">{rich(s["note"])}</p>'
    return out


def s_steps(s):
    items = ''.join(f'<div><p class="step">{i}. {E(x["step"])}</p><h3>{E(x["title"])}</h3><p>{rich(x["text"])}</p></div>' for i, x in enumerate(s['items'], 1))
    out = f'<h2>{E(s["title"])}</h2><div class="workflow">{items}</div>'
    if s.get('more'):
        out += accordion(s['more'])
    return out


def s_deal(s):
    ph = s.get('photos', [])
    photos = ''
    if ph:
        photos = f'<img class="d-main" src="{href(ph[0]["src"])}" alt="{E(ph[0]["alt"])}">'
        if len(ph) > 1:
            photos += '<div class="d-row">' + ''.join(f'<img src="{href(p["src"])}" alt="{E(p["alt"])}" loading="lazy">' for p in ph[1:3]) + '</div>'
        if s.get('photo_credit'):
            photos += f'<p class="d-credit">{rich(s["photo_credit"])}</p>'
    facts = ''.join(f'<tr><th>{E(k)}</th><td>{rich(v)}</td></tr>' for k, v in s.get('facts', []))
    v = s.get('value')
    vbox = (f'<div class="d-value"><p class="d-label">{E(v["label"])}</p><p><strong>{E(v["headline"])}</strong></p><p class="d-math">{rich(v["math"])}</p></div>' if v else '')
    body = (f'<div class="deal"><div class="deal-photos">{photos}</div><div class="deal-body">'
            f'<p class="d-status">{E(s.get("status", ""))}</p><h3>{E(s["name"])}</h3><p class="d-addr">{rich(s.get("address", ""))}</p>'
            f'<table class="d-facts"><tbody>{facts}</tbody></table>{vbox}</div></div>')
    if s.get('cols'):
        body += s_cols({'title': '', 'cols': s['cols']}).replace('<h2></h2>', '')
    if s.get('links'):
        body += link_cards(s['links'], 'deal-links')
    if s.get('more'):
        body += accordion(s['more'])
    if s.get('evidence'):
        body += f'<p class="evidence">{rich(s["evidence"])}</p>'
    if s.get('cta'):
        body += f'<div class="cta-row" style="margin-top:22px"><a class="btn primary" href="{href(s["cta"]["href"])}">{E(s["cta"]["label"])}</a></div>'
    return split(s['title'], s.get('lead')) + body


def s_team(s):
    ppl = []
    for p in s['people']:
        img = f'<img src="{href(p["photo"])}" alt="{E(p["name"])}" width="96" height="96">' if p.get('photo') else ''
        q = f'<blockquote>{rich(p["quote"])}</blockquote>' if p.get('quote') else ''
        ppl.append(f'<article class="leader"><div class="leader-id">{img}<div><h3>{E(p["name"])}</h3><p>{E(p["role"])}</p></div></div><p>{rich(p.get("bio", ""))}</p>{q}</article>')
    return split(s['title'], s.get('lead')) + f'<div class="leaders">{"".join(ppl)}</div>'


def s_close(s):
    btns = ''.join(f'<a class="btn{" primary" if b.get("primary") else ""}" href="{href(b["href"])}">{E(b["label"])}</a>' for b in s.get('buttons', []))
    return (f'<h2>{E(s["title"])}</h2><p class="closing">{rich(s["body"])}</p><div class="cta-row">{btns}</div>'
            + (f'<div class="caution">{rich(s["caution"])}</div>' if s.get('caution') else ''))


MODULES = {'prose': s_prose, 'cols': s_cols, 'accordion': s_accordion, 'cards': s_cards, 'table': s_table,
           'gallery': s_gallery, 'steps': s_steps, 'deal': s_deal, 'team': s_team, 'close': s_close}


def recap(r):
    ppl = ''
    for p in r['people']:
        face = (f'<img src="{href(p["photo"])}" alt="{E(p["name"])}" width="52" height="52">' if p.get('photo')
                else f'<span class="initials" aria-hidden="true">{E("".join(w[0] for w in p["name"].split()[:2]).upper())}</span>')
        ppl += f'<div class="who-chip">{face}<span><b>{E(p["name"])}</b>{E(p.get("role", ""))}</span></div>'
    pts = ''.join(f'<li><b>{E(p["title"])}</b> {rich(p["text"])}</li>' for p in r['points'])
    nxt = f'<p class="recap-next"><b>Next steps:</b> {rich(r["next"])}</p>' if r.get('next') else ''
    return (f'<section id="call" class="recap"><div class="recap-head"><div><p class="recap-k">{E(r.get("label", "Call recap"))}</p><h2>{E(r["title"])}</h2></div>'
            f'<div class="people-row">{ppl}</div></div><ol class="recap-list">{pts}</ol>{nxt}</section>')


def paths(p):
    out = f'<section id="start" class="paths"><p class="recap-k">{E(p.get("label", "Where to go from here"))}</p><h2>{E(p.get("title", "Pick a starting point."))}</h2>'
    room = p.get('room')
    if room:
        stats = ''.join(f'<li><b>{E(x["value"])}</b>{E(x["label"])}</li>' for x in room.get('stats', []))
        prev = room.get('preview', room['href'])
        out += (f'<a class="path path-room" href="{href(room["href"])}"><div class="pr-copy"><span class="live"><i></i>{E(room.get("badge", "Live data room"))}</span>'
                f'<h3>{E(room["title"])}</h3><p>{rich(room["text"])}</p><ul class="pr-stats">{stats}</ul><span class="pr-cta">{E(room.get("cta", "Open the data room"))}</span></div>'
                f'<div class="pr-screen" aria-hidden="true"><div class="pr-bar"><i></i><i></i><i></i><span>{E(room.get("url_label", room["href"]))}</span></div>'
                f'<div class="pr-view"><iframe src="{href(prev)}" title="Preview" tabindex="-1" loading="eager" scrolling="no"></iframe></div></div></a>')
    cards = ''
    for i, c in enumerate(p.get('cards', [])):
        tone = ' style="background:var(--hot);border-color:var(--hot)"' if c.get('hot') else ''
        img = f'<img src="{href(c["image"])}" alt="{E(c.get("alt", c["title"]))}" loading="lazy">' if c.get('image') else ''
        cards += (f'<a class="path path-img{"" if img else " no-img"}" href="{href(c["href"])}"{ext(c["href"])}>{img}'
                  f'<div class="pi-copy"><span class="pi-tag"{tone}>{E(c.get("tag", ""))}</span><h3>{E(c["title"])}</h3><p>{rich(c["text"])}</p>'
                  f'<span class="pr-cta">{E(c.get("cta", "Open"))}</span></div></a>')
    if cards:
        out += f'<div class="path-row">{cards}</div>'
    if p.get('jump'):
        out += '<nav class="jump" aria-label="Page sections">' + ''.join(f'<a href="{href(j["href"])}"{ext(j["href"])}>{E(j["label"])}</a>' for j in p['jump']) + '</nav>'
    return out + '</section>'


def client_theme(css, brand):
    """Swap the client-band literals in brief.css for this client's brand tokens."""
    if not brand:
        return css
    c, f = brand.get('colors', {}), brand.get('fonts', {})
    ink = c.get('ink') or c.get('primary_dark') or c.get('primary') or '#1F233C'
    acc = c.get('accent') or c.get('primary') or '#D14600'
    disp = (f.get('display') or {}).get('family') or 'Merriweather'
    body = (f.get('body') or {}).get('family') or 'Montserrat'
    for a, b in (('#1F233C', ink), ('#1f233c', ink), ('#D14600', acc), ('#b33c00', acc), ('rgba(209,70,0,', 'rgba(209,70,0,'),
                 ('Merriweather', disp), ('Montserrat', body)):
        css = css.replace(a, b)
    return css


def render(d, brand, logo, seller_name=''):
    meta, hero = d['meta'], d['hero']
    css = client_theme(open(os.path.join(ASSETS, 'brief.css')).read(), brand)
    css += ':root{--hot:' + E((brand or {}).get('colors', {}).get('accent', '#D14600')) + '}'
    js = open(os.path.join(ASSETS, 'brief.js')).read()
    fonts = d.get('fonts_url', 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Merriweather:wght@400;700&family=Montserrat:wght@400;500;600&display=swap')
    t = hero.get('teaser')
    teaser = (f'<div class="hero-go"><a class="go-room" href="{href(t["href"])}"><span class="live"><i></i>Live</span><span><b>{E(t["label"])}</b><small>{E(t.get("sub", ""))}</small></span></a>'
              f'<a class="go-recap" href="#call">Read the call recap</a></div>') if t else ''
    secs = []
    band_done = False
    for s in d.get('sections', []):
        fn = MODULES.get(s['type'])
        if not fn:
            sys.exit(f'Unknown section type {s["type"]!r}')
        if s.get('band'):
            secs.append(f'<div class="pb-band"><p class="recap-k">{E(s["band"]["label"])}</p><p>{E(s["band"]["text"])}</p></div>')
        cls = ''
        if s.get('theme') == 'client':
            if not band_done and d.get('client_band'):
                cb = d['client_band']
                img = f'<img src="{href(cb["logo"])}" alt="{E(d["client"]["name"])}" width="41" height="40">' if cb.get('logo') else ''
                secs.append(f'<div class="tp-band">{img}<p>{rich(cb["text"])}</p></div>')
                band_done = True
                cls = ' class="tp tp-first"'
            else:
                cls = ' class="tp"'
        sid = f' id="{E(s["id"])}"' if s.get('id') else ''
        secs.append(f'<section{sid}{cls}>{fn(s)}</section>')
    foot = d.get('footer', {})
    mark = (f'<img class="logo-svg" src="{href(logo)}" alt="{E(seller_name or "Seller logo")}" width="150" height="31">' if logo
            else f'<span class="logo-text">{E(seller_name)}</span>' if seller_name else '')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>{E(meta["title"])}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{href(fonts)}" rel="stylesheet">
<style>{css}</style></head>
<body>
<header><div class="brand">{mark}<div class="client"><small>Prepared for</small>{E(d["client"]["name"])}</div></div><span class="private">{E(meta.get("label", "Post-call brief"))}</span></header>
<main class="wrap"><div class="hero"><p class="kicker">{E(hero.get("kicker", ""))}</p><h1>{E(hero["title"])}</h1><p class="intro">{rich(hero["intro"])}</p><div class="hero-bottom"><p class="byline">{"<br>".join(E(x) for x in hero.get("byline", []))}</p>{teaser}</div></div>
{recap(d["recap"]) if d.get("recap") else ""}
{paths(d["paths"]) if d.get("paths") else ""}
{chr(10).join(secs)}
</main>
<footer><div class="footer-inner"><span>{E(foot.get("left", f"Prepared by {seller_name}" if seller_name else ""))}</span><span>{E(foot.get("right", "Not for distribution."))}</span></div></footer>
<script>{js}</script>
</body></html>'''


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
    ap.add_argument('data'); ap.add_argument('--out', required=True)
    ap.add_argument('--brand', help='client brand.json from intake.py, for sections with "theme": "client"')
    ap.add_argument('--logo', help='seller logo for the header (https:// or site-relative); default: the seller company name as text')
    ap.add_argument('--seller', help='seller.json; the build fails if a never_recommend term appears in page text')
    a = ap.parse_args()
    data = json.load(open(a.data))
    text = json.dumps(data, ensure_ascii=False)
    if chr(0x2014) in text or chr(0x2013) in text:
        sys.exit('Em or en dash found in the data file. Rewrite those lines.')
    brand = json.load(open(a.brand)) if a.brand else None
    seller = json.load(open(a.seller)) if a.seller else {}
    out = render(data, brand, a.logo, seller.get('company', ''))
    never_recommend(out, a.seller)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w').write(out)
    print(f'wrote {a.out} ({len(out.encode()):,} bytes)')


if __name__ == '__main__':
    main()
