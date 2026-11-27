# dataroom.json schema

Rendered by `scripts/dataroom.py dataroom.json --out site/dataroom/index.html [--seller seller.json] [--logo URL]`. One static page: sticky top bar, folder-tree sidebar built from the sections, main column. Full example: `assets/postcall/example/dataroom.example.json` (fictional Tamsin Creek Residential, Port Ellery). The example has no `memos` section because memo cards need real shared Google Doc IDs.

All text is plain text and is escaped. Inline links: `{src:URL|Label}` inside any text. Never em or en dashes.

## Top level

| Key | Required | Meaning |
|---|---|---|
| `client.name` / `client.short` | yes | Shown as "Prepared for <name>". |
| `meta.title` / `meta.updated` | yes | Browser title; "Updated <date>" in the top bar. |
| `meta.room_label` | no | Top bar name, default "Data room"; use "Deal data room" only for a deal. |
| `meta.back_href` / `meta.back_label` | no | Link back to the brief page (default `/` and "Back to the brief"). |
| `meta.foot` | yes | One line under the sidebar, e.g. "Public sources only, retrieved <date>. No owner, lender or servicer has been contacted." |
| `sections[]` | yes | Ordered modules below. Each has `type`, `id`, `group` (sidebar folder name), `nav` (sidebar label), optional `count`. |

## Module types

**`lead`**: the opportunity discussed on the call.
`title`, `path`, `lede`, `verdict {label, text}`, `kpis[] {value, label, note}` (4 or 5).

**`memos`**: Google Doc preview cards. `title`, `lede`, `items[] {gdoc_id, title, desc, cta, primary?}`. Cards link to `/view` and embed `/preview`. Only after the user approves sharing each doc as "anyone with link, reader"; sharing is an external action, so ask first.

**`analysis`**: the decision model. `title`, `lede`, optional `chart`, `tables[]`, `note`.
`chart {aria, x_min, x_max, y_min, y_max, x_ticks[] {v, label}, y_ticks[] {v, label}, series[] {name, color, dash?, points[[x, y]]}, hlines[] {y, label}, vlines[] {x, label}}`. Coordinates are data units; the renderer scales them.
`tables[] {title?, columns[], rows[][], note?}`.

**`tables`**: one or two tables side by side (documents, evidence, watch list). `title`, `lede?`, `items[] {title?, columns[], rows[][], note?}`, `layout: "one" | "two"`.

**`opportunities`**: sourced leads, light previews only. `title`, `lede`, `items[] {name, short, address, units, signal, controller, fit, photo?, facts[[label, value]] (6), why, flags[], next, sources[[label, url]]}`. The sidebar lists each item under the group.

**`method`**: `title`, `lede`, `note`.

## Cells

A table cell is a string, or `{"text": "...", "href": "..."}` (link), `{"text": "...", "chip": "pub|ca|own"}` (access chip: public, confidentiality agreement, seller work product), `{"text": "...", "heat": "good|ok|bad"}` (heat colour), `{"text": "...", "tag": true}` (outlined tag), `{"text": "...", "bold": true}`.

## Photos

Always look for a real photo of each lead: the listing (Apartments.com, LoopNet, Crexi, the auction platform), the property or company website, then Firecrawl `images` or search results. Download it into `site/assets/` and reference it as `/assets/<file>`; never hotlink (listing CDNs often block other sites). If none can be found or downloaded, leave `photo` out: the card renders without a photo column and says nothing about it.

## Rules the renderer enforces

- Every `href` is `https://`, a site-relative path (`/...`), `#anchor` or `mailto:`. `http://` and `//host` links fail the build. Section `id`s use lowercase letters, digits and hyphens.
- No em or en dashes anywhere (the build fails).
- `opportunities.items[].sources` must be non-empty.
- `robots` meta is always noindex, nofollow, noarchive.
