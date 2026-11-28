# Sponsor profile template (om-builder-profile.md)

The First run saves this file as `om-builder-profile.md` in the user's working folder (in Claude.ai, as a file the user downloads and uploads with later requests). One file per sponsor. A preparer who works for several sponsors keeps one file per sponsor, named `om-builder-profile-<sponsor-slug>.md`, and the skill asks which one applies when the request does not say.

Sponsor-level rules live here. Deal facts (names, figures, page inventory) never live here; they live in the deal folder and the frozen export.

The build scripts read only the JSON block. The sections after it are rules Claude reads and applies. Leave a value empty rather than guessing; an empty value prints a bracketed placeholder.

````markdown
# Sponsor profile: <sponsor name>

Saved by om-builder on <date>. Say "update my setup" to change any answer.

```json
{
  "sponsor_name": "",
  "website": "",
  "logo": "om-builder-brand/logo.png",
  "colors": {
    "primary": "",
    "secondary": "",
    "accent": "",
    "paper": "#FFFFFF",
    "ink": "#1B1F24",
    "muted": "#5B6470"
  },
  "fonts": {
    "heading": "",
    "body": ""
  },
  "output_format": "html-pdf",
  "disclaimer_file": "",
  "counsel_review": {"reviewed_by": "", "date": ""},
  "footer_legend": "",
  "track_record_file": "",
  "contact": [],
  "display": {
    "currency_symbol": "$",
    "currency_decimals": 0,
    "percent_decimals": null,
    "multiple_decimals": 2
  },
  "deliverable_lines": ["Offering memorandum", "Investment overview"]
}
```

## Design direction
- <one line each: mood, imagery, what never to use>

## Terminology
| Never say | Say instead |
|---|---|

## Retired metrics
- <metrics this sponsor never shows, for example a metric its investors do not use>

## Approved wording
- <exact phrases the sponsor approved, with the date and who approved them>

## Open questions
| # | Question | Recommendation |
|---|---|---|
````

## Field notes

| Field | What it holds | If empty |
|---|---|---|
| `sponsor_name` | The legal or marketing name the OM prints | Prints `[SPONSOR NAME]` |
| `website` | Used once, at the First run, to read colors and fonts | Nothing read |
| `logo` | Path to the uploaded PNG or SVG, relative to this file | The name prints as text |
| `colors` | Hex values. `primary` fills dark pages, tables and the footer bar; `accent` marks rules and stat tiles; `paper` and `ink` are the light page and body text. Optional `accent_ink` for small accent text on paper | Neutral defaults, reported in the read-back |
| `fonts` | CSS font stacks, for example "Inter, Helvetica, Arial, sans-serif". The first font must be installed where the PDF is printed, or the checks say layout is provisional | Georgia and Helvetica |
| `output_format` | `html-pdf` (recommended), `pptx`, or `figma` (needs the Figma connector) | `html-pdf` |
| `disclaimer_file` | Path to the counsel-approved disclaimer text the user uploaded. Printed word for word on the legal page | Legal page prints a COUNSEL TEXT placeholder |
| `counsel_review` | Who reviewed the disclaimer and when, as the user states it | The report says counsel review is not recorded |
| `footer_legend` | The short legend printed in every footer, from counsel-approved text | Footer prints a COUNSEL TEXT placeholder |
| `track_record_file` | Path to the uploaded track record or sponsor bio | Sponsor page stays a draft |
| `contact` | Lines for the back page, exactly as the user gives them | Back page prints a CONTACT placeholder |
| `display` | Rounding for display only. `percent_decimals: null` prints the value exactly as the export holds it; a number rounds to that many places. The export itself is never rounded | Exact percentages, whole dollars, two-place multiples |
| `deliverable_lines` | The document lines this sponsor produces; each line has its own version history | OM and Investment Overview |

The rounding rule is a per-sponsor decision. If `percent_decimals` was never set by the user, ask before the first build (recommended: one decimal), and apply one rule on every page.
