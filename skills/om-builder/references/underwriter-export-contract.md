# Frozen export contract

The OM builder reads figures only from this export. Two things can write it:

1. The sister skill `cre-underwriter`, from its own model (its section "Export for the OM builder").
2. This skill's `scripts/om_export.py build`, from the user's own model, T-12, rent roll or prior OM, when there is no underwriter export (see `references/building-the-export.md`).

Either way the format is the same, so a deal can move between the two without rework.

## What the export holds

One folder per scenario (for example `data/frozen/`):

1. `results.csv`, one row per figure, columns in this order: `id`, `value`, `unit`, `period`, `basis` (actual, trailing, pro forma, projected), `source` (document plus cell or page), `recomputed` (the value re-derived from other figures; blank when there is no independent re-derivation), `notes`.
2. The model file. `cre-underwriter` writes `model.xlsx` (Figures, Cash flows and Inputs sheets). An export built from documents copies the user's own model or statements instead, under their own file names. Optional when no model file exists.
3. `export.sha256`, a SHA-256 line per file. Check it with `shasum -a 256 -c export.sha256` or `python3 scripts/om_export.py check <folder>` (works on any OS).

## Figure ids

Lowercase, dotted, stable across rebuilds. Common ids (use these names so the cross-checks and the example template work):

| Group | Ids |
|---|---|
| Scenario | `scenario.name`, `scenario.hold_years` |
| Deal | `deal.property`, `deal.address`, `deal.units`, `deal.rentable_sf`, `deal.year_built` |
| Price and uses | `price.asking`, `price.proposed`, `price.per_unit`, `price.per_sf`, `uses.<line>`, `uses.total`, `sources.loan`, `sources.equity` |
| Trailing | `trailing.period`, `trailing.total_income`, `trailing.operating_costs`, `trailing.noi`, `trailing.cap_rate_on_price` |
| Projected NOI | `noi.year_N`, `noi.stabilized`, `income.year_N` |
| Fees | `fee.<name>.rate`, `fee.<name>.amount`, `fee.<name>.basis` |
| Distributions | `pref.rate`, `pref.terms`, `promote.tier_N.hurdle`, `promote.tier_N.lp_split`, `promote.tier_N.gp_split` |
| Debt | `debt.amount`, `debt.rate`, `debt.io_years`, `debt.amort_years`, `debt.maturity_years`, `debt.debt_service.year_N`, `debt.dscr.year_N` |
| Rents | `rent.<unit_type>.units`, `rent.<unit_type>.in_place_rent`, `rent.<unit_type>.pro_forma_rent` |
| Renovation | `reno.<group>.cost`, `reno.<group>.units`, `reno.budget_stated` |
| Sale | `sale.exit_cap`, `sale.hold_years`, `sale.cost_pct`, `sale.exit_noi`, `sale.gross_value` |
| Returns | `returns.levered_irr`, `returns.levered_equity_multiple`, `returns.average_cash_on_cash` |

Units: `USD`, `USD per unit`, `USD per SF`, `USD per unit per month`, `fraction` (0.055 means 5.5%), `fraction per year`, `x`, `units`, `SF`, `years`, `year`, `text`. A `text` value is read back exactly as written, so a name like `2026` or an id like `02108` keeps its digits and leading zeros.

## What the results file must cover

- Fee table (every line, with basis).
- Preferred return, with its exact terms.
- Every promote tier with its hurdle.
- Debt terms (amount, rate, interest-only period, maturity).
- Rent schedule by unit type, with unit counts.
- Renovation scope by unit group, with cost and the sum against the stated budget.
- Trailing figures, each with its period.
- Sale assumptions (exit cap, hold period, costs).
- The scenario name the figures belong to.

An item that does not apply (an all-cash deal has no debt) is written as "not applicable" with the document or the user's confirmation as its source. An item no document holds is written blank with a `MISSING:` note.

## Rules

- Never round inside the export. The OM applies the sponsor's display format.
- An internal inconsistency (a stated ratio that does not match its inputs) is flagged in `notes` with a `CONFLICT:` entry, ahead of any plain note. Stage 4 logs each one as CONFLICTED.
- A figure no document holds is a blank `value` with a `MISSING:` entry in `notes`. Stage 4 treats it as hard stop 1 (SPONSOR-DATA).
- A figure rounded in its document carries `PRINTED: <as printed>` in `notes` (for example `PRINTED: $20,833`). The cross-checks use it for the rounding tolerance, so a reload reconciles the same way the export did.
- Refuse to write when a term the math uses is absent. A calculator default never reaches the export.
- A `source` of `UNSOURCED` names no document. A `source` ending "cell not cited" names the document only. Stage 4 logs both as UNVERIFIED until the cell or page is supplied.
- A derived row (for example a cap rate computed from NOI and price) is written only after the user approves its basis, with `source` "derived: <formula>" and a `DERIVED:` note naming who approved it and when.
- A new export gets a new hash. The OM builder refuses to start when the hash differs from the one recorded in the deal's handoff, until the user confirms the new export.
