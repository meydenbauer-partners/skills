# Brand intake

Every GIF is built from one brand kit per client: `<project>/kit/`. The kit is generated from a single file, `kit/brand.json`. Get that file right once and every template picks it up.

## Three ways to get brand.json

1. **From the client's website (default).** Run this command:
   `python3 scripts/brand_from_site.py https://client.com <workDir>/kit`
   It reads the homepage and its stylesheets over plain HTTP (no browser, no login) and prints what it found with a confidence for each item. It never overwrites an existing brand.json; it writes `brand.detected.json` instead unless you pass `--force`.
2. **From a brand kit the user supplies** (hex codes, a logo file, font names, a brand guide PDF). Copy `assets/brand.example.json` to `<workDir>/kit/brand.json`, put the logo file in `<workDir>/kit/brand/`, and fill in the fields. User-supplied values always beat detected ones.
3. **Both:** run the detector, then correct the fields the user gives you.

Then build the kit: `python3 scripts/make_kit.py <workDir>/kit`. Re-run it after any change to brand.json.

## Confirming with the user

The questions, their order and the one-line read-back live in the First run in `SKILL.md`; follow that. The answers are kept twice: in `<workDir>/brand-gif-studio-profile.md` (the profile, plain words the user can read and re-upload) and in `<workDir>/kit/brand.json` (what the scripts read). Keep the two in step whenever the user updates their setup. Detection is a good first guess, not a fact. Treat these as low confidence and ask about them there: fonts marked "close match" (the site uses a paid font, so a free Google look-alike is used), theme marked "default", accent from "most frequent color", and a favicon-only logo.

## brand.json schema

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | Brand name as it should appear next to an icon logo, in titles and in mock alerts. |
| `url` | yes (empty when there is no site) | Public site. Shown in the footer and the mock browser bar without `https://www.`. |
| `logo` | recommended | Path to the logo, relative to the kit folder (or absolute). PNG, SVG, JPG or WebP. Copied to `kit/brand/logo.<ext>`. |
| `logo_type` | no | `icon` (square app icon; shown as a rounded tile plus the brand name, the default) or `wordmark` (a wide logo that already contains the name; shown alone). |
| `logo_invert` | no | `true` turns a single-color dark wordmark white so it shows on a dark theme. Do not use on multi-color logos. |
| `mark` | no | Small symbol for the footer (often the SVG favicon). Omit and the footer shows only the url. |
| `theme` | yes | `dark` (the proven look for feed GIFs) or `light`. Pick the one closest to the client's site; ask if unsure. |
| `colors.accent` | yes | The main brand color. Drives highlights, active states, the italic headline line and step labels. |
| `colors.accent2` | no | A secondary brand color. |
| `colors.highlight` | no | A contrasting color for "decision" chips, the route line and downward flows. Defaults to `accent2`, then to a hue opposite the accent. |
| `colors.bg`, `panel`, `card`, `line`, `ink`, `soft`, `muted` | no | Leave `null` to derive them from the accent and theme. Set them only when the brand guide specifies them. `ink` is main text, `soft` secondary text, `muted` labels. |
| `fonts.display` | yes | Headline font, a Google Fonts family name (for example `Fraunces`, `Inter`, `DM Serif Display`). Needs a 500 weight and ideally a 400 italic. |
| `fonts.body` | yes | Body font, Google Fonts name. Needs 400, 500 and 600. |
| `fonts.mono` | yes | Monospace font for labels and counts, Google Fonts name (for example `JetBrains Mono`, `IBM Plex Mono`, `Source Code Pro`). |
| `tagline` | no | Footer line. If it has several sentences the last one is set in the accent italic ("Plain words. Clear work. *Happy customers.*"). Only use a tagline the client actually uses. Empty shows the brand name. |
| `banned_words` | no | Words package.py must refuse (competitor names, retired product names). |
| `cta` | no | Call to action for the footer, `{"text": "Book a call", "url": "https://example.com/book"}`. Set at the First run. When set, start.py shows it in the footer in place of the plain url (the mock browser bar still shows the url). Keep it under about 32 characters in total. Empty or missing shows the url. |
| `proof_points` | yes | Results the client approved for GIFs, each `{"text": "...", "label": "Client results"}`. Set at the First run; an empty list means no results on any GIF. Ignored by make_kit. |
| `_detected` | auto | What the detector saw and how confident it was. Ignored by make_kit. |

Fonts must be Google Fonts (all are SIL Open Font License or Apache 2.0, so bundling them in the output is allowed). If the client uses a paid font, pick the closest Google family and say so. Never download or embed a paid font file. If a font cannot be downloaded (offline), make_kit prints a warning and falls back to system fonts.

## What make_kit does with it

- Writes `kit/kit.css` with the variables the templates use. The names are historical: `--teal`, `--teal-hi`, `--teal-deep` are the brand **accent** family and `--claude`, `--claude-hi`, `--claude-deep` are the brand **highlight** family. Every color also has an `--name-rgb` triplet for `rgba(var(--teal-rgb),.3)`.
- Derives panels, lines and secondary text from the background for both themes, then checks WCAG contrast. It nudges derived text colors until they reach 4.5:1 against the background and the cards, and prints every ratio. A ratio flagged "WARNING under 4.5" means a color the user supplied fails AA; tell them and suggest a darker or lighter shade.
- Downloads the three font families into `kit/fonts/` and maps them to the aliases `BrandDisplay`, `BrandBody`, `BrandMono`.
- Copies the logo and mark into `kit/brand/` and embeds them in `kit/icons.js` so `<span data-mark="brand">` shows the client's own mark.

## Logo tips

- An apple-touch-icon (180 px square) is the most reliable automatic logo. A 16 to 32 px favicon looks soft at 2x; ask the user for a better file if that is all the site has.
- A wide wordmark on a transparent background: set `logo_type` to `wordmark`. If it is dark and the theme is dark, set `logo_invert` to `true` or switch to the light theme.
- Look at the first rendered frame to confirm the logo is crisp and readable before going further.
