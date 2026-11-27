# Design rules

## Tokens (CSS variables; build.py writes them from brand.json)

| Token | Default derivation | Used for |
|---|---|---|
| `--primary`, `--primary-dk`, `--on-primary` | brand primary; 20% darker; white unless under 4:1 | Buttons, timeline rail, pattern posts |
| `--primary-text` | primary nudged to 4.5:1 on paper | Primary used as text (ghost buttons, links) |
| `--accent`, `--accent-ink` | brand accent; nudged to 4.5:1 | Labels, review step, ticks, italic hero phrase |
| `--paper`, `--mist`, `--line`, `--line-2` | white; primary 5% tint; neutral lines | Page, light bands, rules |
| `--ink`, `--muted` | near-black and grey with a 12 to 14% primary hint | Text (a loud primary never tints body text) |
| `--dark`, `--dark-2` | brand's own dark colour if it has one, else deep muted primary | The one dark section and its cards |
| `--d-ink`, `--d-soft`, `--d-accent`, `--d-line` | derived for 6:1 and 5.5:1 on dark | Text and accents inside the dark section |
| `--letter` | 3% tint | Draft letter and packet cards |
| `--font-display`, `--font-body` | brand.json fonts | Headings and small caps labels; body |
| `--logo-filter`, `--lead-img` | brand.json | Light-logo fix; lead account card photo |

Pin any token in brand.json `colors` when the derivation looks wrong. The build warns when button text contrast is under 4.5:1.

## Fonts

Self-host woff2 (or ttf) in `assets/fonts`; never load fonts from a third-party CDN at runtime. Map commercial brand fonts to free families (intake.py `FONT_MAP`: Garamond to EB Garamond, Caslon to Libre Caslon Text, Didot or Bodoni to Bodoni Moda, Gotham to Montserrat, Futura to Jost, Helvetica to Inter, custom "X Serif" to Source Serif 4). The template is built around a display serif plus a sans body; a sans-only brand still works.

## Radius rule

Cards and images 12px, inner tiles 10px, buttons 8px, tabs and status chips full pill. Do not mix.

## Signature: the trellis

A horizontal wire with six step posts (icon tiles) that light in sequence, one per second, while a dot travels the wire: CSS keyframes on a 6 s loop, `--i` delays per post. The four-step pattern band uses the same idea at 1.5 s per step. Both pause when offscreen (IntersectionObserver toggles `.on`), turn vertical under 768px, and are removed under `prefers-reduced-motion`. Step kinds have distinct styles: Claude (bright outline), Skill (dashed accent outline plus a `/skill-name` chip), Owner review (accent), Your team (plain). Keep exactly six steps.

## Section order, and why

1. Hero: who it is for, the one-line method, a real photo of the client's world.
2. Pattern (4 steps): the operating rule before any detail, so every later example reads as an instance of it.
3. Context: proof that we understand how this client actually sells or operates, with published facts and a source.
4. Accounts: three real, public starting points, so the page is about their business, not ours.
5. Workflows (the one dark section): depth on demand; tabs keep a long page short.
6. Pilot: a bounded, measured first step with pass criteria.
7. Systems we know about: what was found, from where, and what is unknown. Builds trust and scopes integration honestly.
8. Decisions before day one: what the client must answer, turning reading into action.
9. Close: one ask, one button.

## Accessibility and motion

Tabs follow the ARIA tab pattern (arrow keys, Home and End, `#key` deep links; account cards open their tab). All panels are visible without JavaScript; the script hides inactive ones. Skip link, visible focus, alt text on every image, `text-wrap: balance` on h2, tabs wrap on mobile, `figure` margins reset, 16px side gutter on phones, no horizontal scroll at 390px.
