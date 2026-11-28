# Production pipeline and editable sources

## Ownership

| Asset | Single source of truth | Rule |
|---|---|---|
| Verified property facts | Seller package, operating statements and rent roll, kept as files in the deal folder | Evidence, never typed from memory |
| Current leasing facts | Latest dated rent roll or signed lease abstract | A lease newer than the rent roll needs its own abstract |
| Financial figures | The frozen export, hashed (`data/frozen/`) | The OM never computes |
| Approved copy | `content.json`, one entry per page id | Pages pull copy; nobody retypes it into a layout tool |
| Sponsor rules and brand | `om-builder-profile.md` plus uploaded logo and disclaimer files | Set once at the First run; changed only by "update my setup" |
| Sponsor feedback | Revision register (`revisions.md`) | Every comment gets an id before any edit |
| Data pages (tables, charts, numeric pages) | Export plus `content.json` plus the template | Generated, never drawn |
| Hand-built pages | A Figma frame or a PowerPoint slide with native text, generated from the same data | Reviewers mark up; changes go back to data, copy or template |
| Maps, hero and generated imagery | Image folder with a record per asset (origin, license, crop, tool, prompt if generated) | Placed as elements, never as whole pages |
| Final PDF and PPTX | The build output | Never edited after export |
| QA record | One QA report per build | Must pass before delivery |

## Deal folder layout

```
<deal>/
  om-builder-profile.md      (or one level up, shared by the sponsor's deals)
  sources/                   uploaded documents, plus manifest.csv
  figures.json               only when the export is built from documents
  data/frozen/               results.csv, model file, export.sha256
  content.json               copy, one entry per page id
  images/                    image elements with their records
  revisions.md               the revision register
  build/                     om.html, om.pdf, om.pptx, pages/*.png, reports
```

## Build order (HTML and PDF, the default)

Run all of it, in order, every time:

1. `python3 scripts/om_export.py check data/frozen` (hashes and flags).
2. `python3 scripts/build_html.py --content content.json --results data/frozen/results.csv --profile om-builder-profile.md --out build/`
3. `python3 scripts/render.py --html build/om.html --out build/ --expect-pages <N>` (PDF, page PNGs, technical checks).

Exit code 2 from the build means placeholders, typed numbers, dashes, missing images or contrast failures are open: the file is a draft, not sendable. `render.py` exit 1 means no headless Chrome was found; tell the user to open `build/om.html` in a browser and print to PDF (landscape, no margins, background graphics on), and mark visual QA provisional.

## PowerPoint

`python3 scripts/build_pptx.py` with the same arguments writes `build/om.pptx` with native text, native tables and the same placeholder rules. Render it for QA with LibreOffice when installed (`soffice --headless --convert-to pdf --outdir build/pptx build/om.pptx`, then `pdftoppm`). Write the converted PDF to its own folder so it never overwrites the HTML build's PDF. When the sponsor already has a PowerPoint template, generate into it (python-pptx, or Claude's pptx skill) and keep every figure bound to the export.

## Template and copy rules

- Page patterns: cover, legal, stats, split, table, narrative, sponsor, back. Each keeps the same skeleton (eyebrow, title, optional subtitle, content area, footer bar with legend and page number). A page that fits no pattern gets a note, not a one-off design.
- A figure enters copy only as `{{fig:<id>|<format>}}` or a `fig` field (formats: usd, pct, x, int, year, years, number, text). The build lists digits typed outside a token; bind each one or mark the cell `not_a_figure` when it is a label.
- Legal and footer text come only from the user's uploaded counsel-approved files. Never write or edit them.
- Market statistics carry a `source_line` with source and date on the same page.

## Rules

1. Every page has one named editable source. A page that exists only as a PNG, JPG or flattened PDF page is a DEFECT. Report it and rebuild it; do not patch the image.
2. A full-page image is a defect. An image element inside an editable page is not.
3. Canva and image editors export elements, not whole pages. Keep the design link or source file in the asset record.
4. Run the full build in order every time. Confirm output file times are newer than their sources (`render.py` checks the PDF). A skipped step must fail loudly: a print step that reads a stale HTML produces a stale PDF with no error.
5. Do not edit the exported PDF or PPTX. A change goes into data, copy or template, then the build reruns.
6. Embed fonts. PDF text must be selectable. Keep the file within its size budget (default 15 MB) and report any page that rasterizes.
7. A tool or connector is available only after a trivial read succeeds. If one is off, say so and continue with the next best tool.
8. Never compute a figure in the template. A missing figure goes into the export from a source, or onto the issue log.

## Figma as the layout source

Use this section when the user chose Figma at the First run and the Figma connector is connected.

1. Map each page id to one Figma frame. Record file key, frame node id and page id in a page matrix. A frame with no page id, or a page with two frames, is a defect.
2. Text that holds a figure is bound to the export (variables, a plugin, or a regenerate step from `content.json`), never typed. If the binding cannot be confirmed, treat every figure on the frame as unverified and re-check it against the export.
3. Treat Figma version history and comments as the edit record. Read them with the connector or the REST API (`GET /v1/files/:key/versions`, `GET /v1/files/:key/comments`) and log each sponsor edit and comment in the revision register with its version id, author and timestamp.
4. Name a version after every comment round as a draft (for example `round-3-draft`). Rename it `round-3-approved` only after the approval is recorded in the register. Only an approved name is a build tag.
5. Export PDF pages from the frames, then run the same QA as any other build.
6. Writing to a shared Figma file is an external write: ask first. If Figma is not reachable, say so in the access table and do not claim to have read the history.

## Choosing a source

The user picks the layout source at the First run: HTML and PDF (recommended for numeric pages, because hand edits recreate figure drift), PowerPoint, or Figma. Until they pick, accept any source as long as every page has exactly one named editable source.
