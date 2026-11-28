# Visual QA and technical validation

Render every page to an image at reading size and look at it (`scripts/render.py` writes `build/pages/page-NN.png`). Extracted text alone is not a check. If a font the design uses is not installed where the PDF was printed, say that layout checks are provisional and re-check in the native export.

## Design checks (per page)

| Check | Pass condition |
|---|---|
| Tokens | Colors, fonts and sizes match the sponsor profile; any value outside it is listed |
| One background | One page background and one card fill, not several near matches |
| Contrast | 4.5:1 body text, 3:1 large text, no row under 1.6:1; accent colors only where the profile allows (`build-report.json` lists the token pairs) |
| Grid and margins | Tables and card rows share the same left and right edges |
| Tables | Profile table style; no stray white borders; headers do not wrap awkwardly |
| Images | No clipped legends, no portrait cropped through the eyes, resolution within budget |
| Footer | Identical approved text on every page, or a listed variant with a reason |
| Numerals | One face, one format, same value for the same metric on every page |
| Highlights | No leftover highlight fills from markup rounds |
| No flattened pages | Every page has an editable source; image elements are allowed, image pages are not |

Build one master layout per page pattern (cover, legal, narrative, data table, stat, map, photo-led, people, back cover). Each keeps the same skeleton: eyebrow, title, optional subtitle, content area, footer bar with disclaimer and page number. A page that fits no pattern gets a note, not a one-off design.

## Content checks

- All required pages are present and in order; page count asserted.
- No approved edit omitted; no unrequested edit introduced.
- Terminology sweep from the sponsor profile run on rendered text; zero banned terms; no retired metric shown.
- No unsupported claim. Every bracketed placeholder (SPONSOR-DATA, CONFLICTED, UNVERIFIED, COUNSEL TEXT, CONTACT, IMAGE) resolved, or the document is a draft.
- Every typed number the build listed is bound to the export or confirmed as a label.
- Every figure marked SECONDARY (copied from a prior OM) is listed on the pages that print it.
- Internal audit or flags pages removed. No page implies another OM exists.

## Financial checks

- Every figure matches its figure id in the frozen export (`build-report.json` lists each one with its page and source).
- Every rounded-for-display row in the build report is covered by the sponsor's rounding rule; a rate, fee or split whose stated value changes is high severity until the sponsor confirms.
- Arithmetic reproducible for every sum, product and ratio shown.
- One scenario (hold period, model) across returns, overview and fee pages.
- Fee percentages identical wherever they appear.
- One canonical value per rent or price basis, or the other is footnoted.
- The same metric prints the same way on every page.

## Technical checks

- Page count, order and page size match the template.
- Fonts embedded; text selectable.
- File size within budget; no page rasterized.
- Contrast gates pass.
- Legal page and footers carry the uploaded counsel-approved text word for word.
- PDF pages match the editable source: compare text and a rendered image of each page.
- PDF and PPTX renders agree page for page when both are delivered.

## QA report format

One row per finding: page, check, severity (high, medium, low), evidence (rendered image or extracted value), fix. End with counts by severity and the list of pages that could not be checked and why. A build is not deliverable while any high item is open.
