# brief.json schema (post-call brief page)

Rendered by `scripts/brief.py brief.json --out site/index.html [--brand brand.json] [--seller seller.json] [--logo URL]`. Full example: `assets/postcall/example/brief.example.json` (fictional Tamsin Creek Residential, sold by the fictional Ashby Pike Advisory; seller profile in the same folder). All text is plain text and escaped; inline links are `{src:URL|Label}`. No em or en dashes (the build fails).

The page uses the seller's dark theme. The header shows `--logo` (an https:// or site-relative URL) or, without it, the seller's `company` from `--seller` as text; the default footer reads "Prepared by <company>". A section with `"theme": "client"` wears the client's colours and fonts from `--brand` (the brand.json written by `intake.py`). The first client section is preceded by `client_band` (client logo plus a "styled after, not official" line).

## Top level

| Key | Required | Meaning |
|---|---|---|
| `client.name` | yes | "Prepared for" line. |
| `meta.title`, `meta.label` | yes | Browser title; small label top right. |
| `hero.kicker`, `hero.title`, `hero.intro`, `hero.byline[]` | yes | Opener. The title names the client's problem in their words, not the seller's services. |
| `hero.teaser {label, sub, href}` | if there is a data room | Pulsing white button above the fold, usually `href: "#start"`. |
| `recap` | yes | `label?` (default "Call recap"), `title` ("What we covered on <date>."), `people[] {name, role, photo?}` (initials are drawn when no photo), `points[] {title, text}` (3 to 6, best 5), `next` (next steps as agreed on the call). |
| `paths` | yes | `label?`, `title?` (default "Pick a starting point."). `room {href, title, text, stats[] {value, label}, url_label, preview?, badge?, cta?}` (live, auto-scrolling preview of the data room), `cards[] {href, image?, tag, title, text, cta, hot?}` (1 to 3 cards; use the client's photos from intake.py's brand.json, otherwise omit `image` for a plain dark card; `hot` paints the tag in the client accent), `jump[] {label, href}` (pill links to every section and memo). |
| `client_band {logo?, text}` | if any client-themed section | |
| `sections[]` | yes | Modules below, in reading order. Optional `id`, `theme`, `band {label, text}` (a big divider line before the section). |
| `footer {left, right}` | no | |

## Modules

| type | fields | use |
|---|---|---|
| `prose` | `title`, `lead`, `body[]` | A point of view in two columns. |
| `cols` | `title`, `lead?`, `cols[] {title, text[]? or items[]?, who?, who_role?, pre?}`, `style?` (`phases`, `people`), `callout?`, `note?` | Three ideas, three people, or a 30/60/90 plan (`pre` = "Days 1 to 30"). |
| `accordion` | `title`, `lead`, `items[] {title, sub, source?, decision?, body[]?, items[]?, table?, next?, open?}`, `note?` | Decisions or detail people expand. Animated, labelled Expand and Collapse. Open the first one only. |
| `cards` | `title`, `lead`, `items[] {href, tag, title, desc?, cta, primary?}`, `callout?` | Examples, case studies, memos, tools. |
| `table` | `title`, `lead`, `columns[]`, `rows[][]`, `note?` | Stack maps, comparisons. Cells are strings or `{text, href}`. |
| `gallery` | `title`, `lead`, `items[] {img, title, sub}`, `summary?`, `more?` (an accordion item), `note?` | Properties, locations, products. |
| `deal` | `title`, `lead`, `photos[] {src, alt}`, `photo_credit`, `status`, `name`, `address`, `facts[[k, v]]`, `value {label, headline, math}`, `cols[]`, `links[]` (cards), `more?`, `evidence`, `cta {label, href}` | One specific opportunity (an asset, an account, a contract). |
| `steps` | `title`, `items[] {step, title, text}`, `more?` | A repeating rhythm or process (4 steps). |
| `team` | `title`, `lead`, `people[] {name, role, photo, bio, quote?}` | Who to talk to. |
| `close` | `title`, `body`, `buttons[] {label, href, primary?}`, `caution` | One ask plus the "resource guide, not a proposal" line. |

Site-relative images (for example `/assets/team-photo.webp`) must be copied into `site/assets/` before deploy. The example uses no photos: every image field is optional except `gallery` items.

## Order that works

hero, recap, paths, the thing they care about most (deal or core problem), proof (cards), the playbook modules, team, close. Keep the data room one click from the top in three places: hero teaser, room card, jump pills.
