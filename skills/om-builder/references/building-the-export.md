# Building the export from the user's own documents

Use this when there is no frozen export from `cre-underwriter` (or another underwriting tool that writes the same contract). The skill then writes the export itself, from what the user uploads, and flags everything it could not source. It never fills a gap with an estimate, a market norm or a calculator default.

## Accepted inputs, best first

| Input | What it gives | How to read it |
|---|---|---|
| The sponsor's model (Excel or Google Sheets export) | Price, uses, debt, fees, waterfall, projections, returns | `openpyxl.load_workbook(path, data_only=True)` for cached values; cite `File.xlsx Sheet!Cell`. A formula cell with no cached value is read as missing, never recalculated by hand |
| T-12 operating statement | Trailing income, costs, NOI and the period | Cite `File.pdf p.N`; record the period exactly as printed |
| Rent roll | Unit counts and in-place rents by unit type, and its date | Cite the file and the summary cell or page; record the rent roll date |
| Lender quote or term sheet | Debt amount, rate, interest-only period, maturity | Cite the page |
| An existing OM or Investment Overview | Whatever it prints | Secondary source only (see below) |
| Numbers typed in chat | Nothing on its own | Ask for the document that holds them; a chat number is not a source |

## Steps

1. **Name the scenario.** Ask which case and hold period the OM prints, with a recommended answer (the case the model labels base or sponsor case). One export holds one scenario. **Done when** the user has named it.
2. **Inventory the documents** with the source discovery rules in `references/provenance-and-conflicts.md`. **Done when** every uploaded file is listed with its read method.
3. **Draft `figures.json`** in the deal folder, in the format of `assets/example-deal/figures.json`. For each figure: copy the value exactly, set unit, period and basis, cite the file plus cell or page, and put the printed text in `printed` when the document shows a rounded value ("5.50%"). Values are stored unrounded and as fractions for percentages (5.5% is 0.055).
   - No document holds it: write `"value": null`. Do not estimate.
   - Two documents disagree: keep the governing one (model over a prior OM; a newer dated document over an older one only when the rules allow), and add a `known_conflicts` entry naming both.
   - A contract item that does not apply (no debt, no renovation): add it to `not_applicable` only with the document or the user's confirmation as the source.
   - A ratio the documents do not state, such as a cap rate: leave it out. The check step reports it as derivable; add it as a derived row (`formula` plus `approved`) only after the user approves the basis (which NOI, which price).
   **Done when** every page the user asked for has its figures in the file or listed as null.
4. **Write the export:** `python3 scripts/om_export.py build figures.json --out-dir data/frozen`. Act on the exit code: 1, fix the input it names; 2, list every MISSING, UNSOURCED and CONFLICT row for the user as questions for the sponsor; 3, a different export already exists, so pass `--replace` only after the user confirms. **Done when** the check prints OK and the user has every flagged row.
5. **Tell the user what could not be sourced**, grouped as: missing (no document holds it), unverified (document named, cell or page not found), conflicted (both values and both sources), derived (formula and who approved it), secondary (from a prior OM only).

## A prior OM as the only source

A prior OM is marketing material, not the model. Figures copied from it carry the OM file and page as their source and the note `SECONDARY: from a prior OM, not the model`. The report lists them for the sponsor to confirm against the model, and the QA report marks every page that prints one. If the user wants a revision of that OM only (no new numbers), say that the figures are carried over as printed and are not re-verified.

## Excel reading notes

- Load twice when needed: `data_only=True` for values, `data_only=False` to see whether a cell is a formula. Cite the cell, not the label next to it.
- Hidden sheets and columns count; say when a figure came from one.
- Two tabs with different hold periods or cases means two scenarios: hard stop 4 unless the user named the governing one.
- Percent cells hold fractions (0.055) with a percent number format; store the fraction.
