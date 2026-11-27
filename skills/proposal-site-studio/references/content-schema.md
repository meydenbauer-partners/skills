# content.json schema

Full working example: `assets/template/example/content.example.json` (Quillfield Orchards, a fictional company). Keys starting with `_` are notes and are ignored. All text is plain text (HTML is escaped). Use real typographic quotes and apostrophes; never em or en dashes.

**Source links:** write `{src:key|Label}` inside any text field; `key` must exist in `sources`. Example: `"Expansion effective January 1, 2027. {src:news|Announcement}"`.

| Key | Required | Meaning |
|---|---|---|
| `client.name` / `short` / `slug` | yes | Legal-ish display name, short name for headings, URL slug (used for the Vercel project). |
| `meta.title` / `description` / `prepared` | yes | Browser title, meta description, month and year shown in the footer. |
| `nav[]` `{label, href}` | yes | In-page links (`#accounts`, `#workflows`, `#pilot`). Links to dropped sections are removed automatically. |
| `sources{key: url}` | yes | Every public source cited anywhere. |
| `hero.label` | no | Small caps line; default "Prepared for <client>". |
| `hero.title` + `hero.title_em` | yes | H1; `title_em` is the italic accent phrase at the end. |
| `hero.lede` | yes | One or two short sentences. |
| `hero.buttons[]` `{label, href}` | yes | In-page anchors only (the build rejects outbound links here). First is solid, rest ghost. |
| `pattern.title`, `pattern.steps[4]` `{title, text, review?}` | yes | Exactly 4 steps; `review: true` paints the owner-review step in the accent colour. |
| `context.title` / `body` | yes | Why the page fits how this client works. |
| `context.portfolio[]`, `portfolio_label` | no | Brands, product lines or channels (small caps row). |
| `context.facts[]` `{value, label}` | no | Up to 3 published numbers. Requires `context.source_note`. |
| `context.source_note` | if facts | e.g. "As published by <client>. {src:about|About us}". |
| `accounts` | no (section dropped if absent) | Starting accounts or opportunities. |
| `accounts.items[3]` `{name, summary, question, tab, tag?, question_label?, go?}` | | First item is the large photo card (uses photo role `lead`); `tab` opens that team tab; `tag` e.g. "Recommended first". |
| `accounts.fine` | | Research label and the contacts caveat ("relevant people, not verified decision makers"). |
| `workflows.label` / `title` / `fine` | yes | Dark section heading and footnote (assumptions: file-based, nothing sent). |
| `workflows.kind_labels{}` | no | Rename step kinds, e.g. `{"claude": "Studio"}`. |
| `workflows.legend_labels{}` | no | Legend text per kind (`claude`, `skill`, `review`, `team`). |
| `workflows.units[]` | yes | One tab each (2 to 5 works; 4 is the reference). |
| `pilot` | no | 30-day pilot or sprint. `weeks[4] {label, title, text, out}`, `accept_title`, `criteria[] {text, note?}`, `accept_caption`. Uses photo role `accept`. |
| `systems` | **yes** | `title`, `lede`, `items[] {name, status, text}`. |
| `ready` | no | `title`, `decisions[]` (3 to 6 questions), `setup_title`, `setup[] {need, answer}`. |
| `close.title` / `body` | yes | Closing ask; the CTA button comes from seller.json. Uses photo role `close`. |
| `footer.note` | yes | What is public-source and what needs internal files. |

## Unit (one team tab)

```json
{"key": "sales", "tab": "Sales", "title": "Prepare sharper account reviews.",
 "standfirst": "One sentence on what gets drafted and who checks it.",
 "flow": "Account review and follow-through",
 "steps": [6 x {"kind": "input|claude|skill|review|team|output", "title": "...", "text": "...", "skill": "/name (skill kind only)"}],
 "example": {"title": "...", "why": "... {src:key|Label}", "kicker": "Worked example", "blocks": [...]},
 "library": [3 x {"title", "in", "out", "rule"}], "library_title": "optional"}
```

Step kinds: `input` (what the owner supplies), `claude` (Claude drafts or checks), `skill` (a packaged, repeatable skill does this step; must name it as `/skill-name`), `review` (named owner approves), `team` (people do it), `output` (what exists at the end). Exactly 6 steps: the animation is timed for six.

## Example blocks (`example.blocks[]`)

| type | fields | use |
|---|---|---|
| `brief` | `items[] {label, text, guard?}` | Objective, first question, desired close; `guard: true` = boundary line in accent. |
| `people` | `heading`, `note`, `rows[] {name, role, use}` | Public roles only, each with a source in `role`. |
| `letter` | `subject`, `body[]`, `note` | Unsent draft; `note` must contain "Not sent" or "Unsent". |
| `packet` | `images[] {src, alt}`, `pages[] {label, text}` | Product shots plus a page outline (images relative to content.json). |
| `check` | `caption`, `note`, `columns[3]`, `rows[] {field, source, status, tone: ok|hold|own}` | Completeness checks. |
| `timeline` | `items[] {date, text, now?}` | Dated evidence; `now` marks the rule. |
| `calc` | `title`, `note`, `cells[] {label, value, diff?}`, `question_label`, `question` | Worked numbers; `note` must say illustrative or synthetic. |
| `note` | `text` | One plain paragraph. |

## Systems item

`{"name": "Online store platform", "status": "public", "text": "Direct-to-consumer orders. ... {src:key|Source}"}`. Status: `confirmed` (client or their documents say so), `public` (visible in public sources), `not_established` (expected but unknown; say what to confirm).

## brand.json (written by intake.py)

`name`, `url`, `logo`, `mark`, `logo_filter?`, `colors{primary, accent, + optional pins: primary_dark, primary_text, on_primary, accent_ink, paper, mist, line, line_2, ink, muted, letter, dark, dark_2, dark_ink, dark_soft, dark_accent}`, `fonts{display, body: {family, fallback, files{"400-normal": path, ...}}}`, `photos{hero, context, lead, accept, close: {src, alt, position?}}`. Paths are relative to brand.json. A dark `paper` turns the whole page dark (seller brands such as a dark-mode site).
