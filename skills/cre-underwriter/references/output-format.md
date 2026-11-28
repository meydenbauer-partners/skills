# Output format (display and rollup standard)

Applies to every deliverable from this skill: the Word memo (built by `scripts/build_docx.py`), the markdown memo, the chat summary, and any paste into email or a document. The matching fill-in skeleton is `../assets/memo-template.md`. This file is the rulebook; the template is the shape. The user's profile chooses Word or markdown and supplies any branding; the rules below hold either way.

Why it exists: investment memos fail readers in the same few ways. They frame the deal for the wrong seat, roll numbers up in an order that is hard to follow, break in formatting, paraphrase contract terms, and use long AI dashes. Every rule below answers one of those.

## 1. Hard rules (a memo that breaks one is not done)

1. **No em dashes and no en dashes anywhere.** Not in headings, tables, ranges, bullets or quotes you paraphrase. Readers take them as a tell of machine writing and they also convert badly in Word. Use a comma, colon, period, parentheses or the word "to" (ranges: "6.0% to 6.5%", "Years 1 to 5"). Negative numbers use the plain ASCII hyphen: -198,361. Before sending, scan the memo for the two characters and remove every one. If a source document you quote contains one, quote it in a code span or replace it with "to" and say so.
2. **Exact contractual terms, verbatim.** Splits, prefs, hurdles, fees, catch-ups, rates, amortization, IO periods and covenants are reproduced exactly as written in the approved source (operating agreement, term sheet, model input cell, lender deck). Write "70/30" if the source says 70/30; never "about 70/30", "70-30" or "roughly a 30% promote". Cite the source cell or page beside the term. If two sources disagree (for example the deck and the model), show both, verbatim, and flag the conflict. Do not normalize.
3. **Units on everything.** Every table has a units line or unit-bearing headers (USD, USD per unit, %, x, bps, years). Every number carries a tag (S sponsor-stated, R rebased by you, D derived or buyer-confirmed, A assumption to confirm) in a Tag column or a footnote.
4. **Number formats.** Dollars whole with thousands separators and no cents (10,400,000). Percentages one decimal (16.4%). Multiples two decimals with x (2.07x). Spreads in basis points as whole numbers (218 bps). Years as integers. Do not mix "USD 10.4M" style in tables; it is allowed only in narrative.
5. **Calculation trail as compact rows.** Each derived headline number gets one row: input, formula, result. Example: `Year 5 NOI 1,130,000 / exit cap 6.25% = 18,080,000`. No paragraphs of algebra.
6. **Narrative at most about 120 words per section.** Lead with the conclusion. Bullets beat prose. Numbers in narrative must match the tables exactly.
7. **GP-buyer framing by default.** Write as the buyer deciding whether to buy, at what price and with what capital stack. LP net returns are a secondary table, not the headline. A profile whose seat is LP flips this (`lp-review.md`).

## 2. Rendering rules for chat and markdown memos (the Word memo follows section 6)

- Standard GitHub markdown only (this is also the format of the markdown memo when the profile prefers it): `#` headings (H2 and H3), pipe tables, `-` bullets, `**bold**`, code spans and fenced code blocks.
- No HTML tags, no `<br>`, no nested tables, no app-specific syntax (callouts, toggles, mentions, colored text), no LaTeX, no emoji, no footnote syntax `[^1]` (write "Note 1:" lines under the table instead).
- **Tables have at most 7 columns** so they do not wrap on a laptop chat window. Split wide data into two tables rather than adding columns. Keep cell text short; move explanations to a note line under the table.
- One blank line before and after every table, or a paste into Word or a docs tool will merge it into the paragraph.
- Bold only the header row label of a total line, not whole tables.
- Charts belong in the Word memo (section 6), not in chat. Never manufacture a chart from estimated data.

## 3. Fixed section order

Sections always appear in this order, with these titles, so the reader finds the same number in the same place on every deal. If a section has no data, keep the heading and write one line saying what is missing and which killer question asks for it.

| # | Section | What it must contain |
|---|---|---|
| 0 | Intake gate | Found / missing table for OM, T-12, rent roll, sponsor model, debt terms; assumptions adopted to proceed |
| 1 | Executive summary | Verdict (GO, GO-AT-PRICE or PASS), recommended max bid, 5 key numbers, 3 reasons; fits on one screen |
| 1b | Key judgments and confidence | 6 to 10 judgments a reader could act on, each with confidence % and what would change it |
| 2 | Price and basis | Asking vs proposed, per unit and per SF, all-in build with GP fees flagged |
| 3 | NOI bridge | NOI bases table (T-12, T-3 or run-rate, broker, Year 1, stabilized) with going-in caps; itemized bridge T-12 to Year 1 and Year 1 to stabilized |
| 4 | Yield and spread | Untrended YoC, stabilized YoC, exit cap, development spread |
| 5 | Debt and coverage | Max loan at stated DSCR and debt yield on in-place and Year 1 NOI; loan proposed; DSCR by year |
| 6 | Project returns | Unlevered and levered IRR, EM, average cash-on-cash on total equity before promote; annual cash flow table |
| 7 | Max bid | Price that hits each target levered IRR, with the target tagged A until the buyer confirms it (D, buyer-confirmed, once the profile holds a user-sourced hurdle) |
| 8 | GP economics and LP net | Fees by line, promote, GP co-invest return; then LP or class net returns |
| 9 | Business-plan test | Capex per unit, renovation premium, return on cost, rent comp support |
| 10 | Market evidence | Sale comps, cap-rate surveys, rent comps per `market-research.md`, each labeled V or U |
| 11 | Sensitivities | Exit cap, rent premium, opex, timing, price; verdict shown in each cell |
| 12 | Sponsor model review | Reconciliation table vs sponsor figures; formula defects and hardcodes found |
| 13 | Killer questions and open items | 3 to 7 specific questions, each pointing to a line or cell |
| 14 | Calculation trail and sources | Input, formula, result rows; source list with file, page or cell |

## 4. Executive summary pattern (section 1)

```
## 1. Executive summary

**Verdict: GO-AT-PRICE. Max bid USD 10,131,010 at a 15.0% levered IRR on the market-evidence case (target to confirm); walk away above it. PASS at the proposed USD 13,200,000.**

| Key number | Value | Tag |
|---|---|---|
| Proposed price | 13,200,000 | S |
| Max bid at 15% target, market-evidence case | 10,131,010 | D |
| Levered IRR at proposed, sponsor / market evidence | 9.7% / 0.9% | D |
| Year 1 DSCR, market evidence | 1.21x | D |
| Development spread (stabilized YoC less exit cap) | -18 bps | D |

- Reason 1 with the number and the section it comes from.
- Reason 2.
- Reason 3, including what flips the verdict.
```

(Figures from the fictional Juniper Flats example.)

## 5. Verdict vocabulary

- **GO**: proposed price is at or below the max bid, minimum DSCR clears the floor, and the +100 bps exit cap case still returns at least 1.00x equity.
- **GO-AT-PRICE**: the deal works at a lower price; state that price (the max bid) and the walk-away price.
- **PASS**: no reasonable price reaches the target, or coverage fails, or the business plan is not supported.

The calculator's verdict is a mechanical screen. The memo's verdict is the analyst's call, must cite numbers, and must state the input set that flips it.

## 6. Word memo (default deliverable unless the profile says markdown)

- Build with `scripts/charts.py` then `scripts/build_docx.py`; content order follows section 3, opening with the verdict callout and KPI tiles. The first tile is the max bid on the decision case.
- Branding comes only from the profile: firm name, logo file, primary and accent colors, fonts (`--brand brand.json` or a `brand` block in the memo JSON). With no branding the memo uses a neutral palette and no logo. Never invent a logo or a color.
- Heat-code IRR tables against the target: green at or above target, amber within 5 points below, red under that. State the legend under the table.
- Three charts by default: price vs project IRR (all cases, hurdle lines, contract and ask markers), NOI bridge, market evidence vs the deal. Each chart cites its source under the plot.
- Confidence: the verdict states its confidence, KPI tiles carry a confidence line, and a "Key judgments and confidence" table (judgment, confidence, what would change it) follows the executive summary. Bold claims below 90% carry "(confidence N%)" inline. Colors: green 90% or more, amber 70% to 89%, red below 70%.
- Status colors in charts: green supported, amber warning or forecast, red unsupported, gray neutral. Use them only when the color carries a verdict.
- Text columns stay left-aligned; only all-number columns right-align (the builder does this automatically).
- Same hard rules as chat: no dashes, verbatim terms, units and tags, numbers identical to the chat summary.
- Render to PDF and inspect every page for clipped tables, orphaned headings and unreadable charts before sending.

## 7. Pre-send checklist

1. Zero em or en dash characters in the memo.
2. Every contractual term verbatim with its source.
3. Every table at most 7 columns, with units and tags.
4. Section order matches section 3; empty sections say what is missing.
5. Executive summary fits on one screen and names the max bid.
6. Numbers in narrative match the tables.
7. Sponsor figures shown untouched beside your figures (gate 2).
8. Placeholders: none, except `[SPONSOR-DATA]` items that also appear in the killer questions.
