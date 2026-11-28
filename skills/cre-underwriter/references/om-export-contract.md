# Frozen export contract (for an offering memorandum builder)

An offering memorandum (OM) or investor deck should read its figures from one frozen file, never recompute them. `scripts/to_om_export.py` writes that file from the calculator input for one case. Any OM workflow, human or automated, that reads `results.csv` can use it.

## What the export writes

Three files in one folder, one scenario per folder:

1. `model.xlsx`, the workbook: Figures, Cash flows and Inputs sheets.
2. `results.csv`, one row per figure: `id`, `value`, `unit`, `period`, `basis` (actual, trailing, pro forma, projected), `source` (document plus cell or page), `recomputed` (value re-derived from inputs; blank when no independent re-derivation exists), `notes`.
3. `export.sha256`, a SHA-256 of the workbook and of the results file. Check it with `shasum -a 256 -c export.sha256` (macOS) or `sha256sum -c export.sha256` (Linux).

## What the results file must cover

- Fee table (every line, with basis).
- Preferred return, with its exact terms.
- Every promote tier with its hurdle.
- Debt terms (amount, rate, interest-only period, maturity).
- Rent schedule by unit type, with unit counts.
- Renovation scope by unit group, with cost and the sum against the stated budget.
- Trailing figures, each with its period.
- Sale assumptions (exit cap, hold period, costs).
- The scenario name (for example the hold period) the figures belong to.

## Rules

- Never round for display inside the export. The OM applies its own display format.
- Flag any internal inconsistency (a printed figure that does not match its inputs) in `notes` with a `CONFLICT:` entry, ahead of any plain note.
- Write a figure no document holds as a blank `value` with a `MISSING:` entry in `notes`. The OM must not print it until a document supplies it.
- Refuse to write when a term the math uses is absent. A calculator default never reaches the export. A zero needs a document or the deal owner's confirmation.
- A `source` of `UNSOURCED` names no document. A `source` ending "cell not cited" names the document only. Treat both as unverified until the cell or page is supplied.
- A new export gets a new hash. The script will not overwrite a different export in the same folder unless `--replace` is passed, and that flag is passed only after the deal owner confirms the new export.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | Complete | Run the hash check; hand over the three files and every CONFLICT row |
| 1 | Nothing written: a calculator gate failed, a term the math uses is absent, or the input is invalid | Fix the cause (never tune inputs) or report it to the deal owner |
| 2 | Written, but a row is MISSING or UNSOURCED | List each row for the deal owner as a question for the sponsor |
| 3 | Nothing written: a different export is already in the folder | Pass `--replace` only after the deal owner confirms |
