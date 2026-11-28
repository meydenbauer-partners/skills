# GP-buyer workflow (default mode)

The question this mode answers: **should the buyer purchase this asset, at what price, with what capital stack, and what does the GP earn?** The buyer is the operator (the GP). LP net returns are reported, but second.

Read with: `output-format.md` (display rules), `../assets/memo-template.md` (skeleton), `market-research.md` (comps), `underwriting-math.md` (formulas), `model-integrity-gates.md` (gates).

## Step 0. Intake gate: "will it work with these files?"

Run this first, every time, and show it as section 0 of the memo. Never stall on missing files: proceed with labeled assumptions and turn each gap into a killer question.

| Input | Found? | File and location | Used for | If missing |
|---|---|---|---|---|
| Offering memorandum or flyer | yes / no | file, page | identity, unit mix, broker NOI, comps | screen only from what is supplied |
| T-12 operating statement | yes / no | file, sheet or page | trailing NOI, entry cap, NOI bridge | use broker current NOI, tag S, mark entry cap "not trailing" |
| Rent roll | yes / no | file, sheet | in-place rent, loss-to-lease, premium | use OM unit mix averages, tag S |
| Sponsor or broker model (Excel) | yes / no | file, tabs | pro forma NOI path, fees, waterfall | build Year 1 to 5 from stated growth, tag A |
| Debt terms | yes / no | term sheet, deck page, model cell | loan size, rate, IO, amortization | use the debt defaults in the profile; without them, ask, or carry a labeled assumption (tag A) and say it moves the verdict |

Rules:
- Confirm property name, address, unit count and reporting periods across files before any math. Different properties stay separate.
- State in one line whether the output will be a full GP underwriting or a preliminary screen, and why.
- Every assumption adopted to proceed is tagged A and listed in section 13.
- A thin package (OM only) still gets the full section structure; sections without data say what is missing.
- **Never fill a missing operating line with a "typical" ratio.** A missing T-12 or opex build stays missing and goes in the killer questions (`model-integrity-gates.md`, Defect 4).

## Step 1. Read the sponsor Excel model (when supplied)

Use code execution with `openpyxl` (load once with formulas, once with `data_only=True` for cached values). If `openpyxl` is unavailable, unzip the xlsx and read `xl/worksheets/*.xml` plus `xl/sharedStrings.xml`.

1. **Map the tabs.** List every sheet with its role: inputs, rent roll, operating pro forma, levered cash flow, unlevered cash flow, waterfall, sources and uses, capex, scratch. Flag scratch or template tabs that feed nothing.
2. **Find the inputs.** Price, units, SF, closing costs, fees, capex, reserves, loan sizing, rate, IO, amortization, exit cap, sale costs, hold, pref, promote. Record the cell for each so terms can be quoted verbatim.
3. **Trace the headline outputs back.** For NOI, DSCR, exit value, IRRs: read the formula, confirm the referenced cells, and recompute independently.
4. **Detect hardcodes.** A number typed into a row that is otherwise formulas, or a labeled input with no source note, is a hardcode. List each with its cell and whether it drives an output.
5. **Detect formula defects.** Check at least:
   - Promote or LP split applied inside a tab labeled unlevered or property-level. Unlevered and project-level returns must be struck before any promote. A tab that multiplies profit by the LP's share of common reports a lower "unlevered" IRR than the property earns.
   - Loan amortization that mixes annual and monthly conventions, or uses the absolute year number as the amortization period after an IO period. Either one misstates the payoff at sale.
   - IO modeled as a 1,000-year amortization hack (acceptable numerically; note it).
   - Exit value on forward vs trailing NOI; sale costs and exit fees netted; loan payoff deducted.
   - Waterfall tiers that can go negative (GP absorbing losses) or accruals that go negative (pref overpaid).
   - Sources and uses that do not tie, or a deck that shows different totals from the model.
   - Summary tabs with stale template values.
6. **Reproduce, then rebase.** First reproduce the sponsor's numbers with their method (gate 2). Then show your view beside it. A difference over 100 bps needs a named cause.

If the user's own model was uploaded at First run (the profile lists it), read it the same way and note where their usual assumptions (expense ratios, reserves, debt terms, exit cap spread) differ from the sponsor's. Their model shapes your rebase; it does not override a document.

## Step 2. GP-buyer analysis

Run `scripts/gp_underwrite.py` whenever code execution is available (see "Running the calculator" below). Without code execution, compute the same items by hand with the formulas in `underwriting-math.md` and say the calculator did not run.

Required outputs:

1. **Price and basis:** asking vs proposed, discount, per unit and per SF, all-in basis with every line, GP fees flagged.
2. **NOI bases:** T-12, T-3 or run-rate, broker or OM, Year 1, stabilized. Going-in cap on price for each; label which is trailing and which is run-rate or pro forma. Entry cap is T-12 NOI over price (gate 5).
3. **NOI bridge:** itemized T-12 to Year 1 and Year 1 to stabilized, every adjustment a line with source. The bridge must tie with zero residual or the residual is shown.
4. **Yield on cost:** untrended (Year 1 NOI over all-in) and stabilized (stabilized NOI over all-in). **Development spread** = stabilized YoC minus exit cap, in bps. Under 100 bps is thin; negative means the plan destroys value at the assumed exit.
5. **Debt sizing:** max loan at the stated DSCR (amortizing and IO payment) and at the stated debt yield, on in-place and Year 1 NOI. Compare to the proposed loan. Tag DSCR and debt-yield minimums A unless a term sheet states them. DSCR by year on NOI.
6. **Project returns before promote:** levered IRR, EM and average cash-on-cash on total equity; unlevered property IRR and EM on all-in. These are the GP's deal returns.
7. **Max bid:** solve for the price at which levered IRR on total equity equals the buyer's target. Targets come from the profile (`target_levered_irr`, `also_show_irr`); with no profile value, use 15% with 20% also shown, tagged A until the buyer confirms it.
8. **GP economics:** each fee by line (acquisition, construction management, asset management, disposition or exit, financing), promote, GP co-invest contribution and return. Total GP take. If the GP's share of common equity is unknown, say so and ask.
9. **LP net returns:** secondary table by class (pref equity, common LP).
10. **Business-plan test:** capex per unit, renovation premium per unit per month, annual premium, return on cost on interior and total capex, and whether rent comps support the renovated rent (section 10).
11. **Sensitivities:** exit cap (+0, +50, +100 bps), renovation premium achieved (100%, 75%, 50%), opex (+0, +5%, +10%), timing (plan delayed 1 year), purchase price (-10% to +10%). Each cell shows levered IRR, EM and the verdict. The grids must reach more than one verdict (gate 4).
12. **Verdict for the GP:** GO, GO-AT-PRICE or PASS, with the max bid, the walk-away price and the input set that flips it.

## Three cases

Run the calculator once per case, each with its own input file:

| Case | Inputs | Use |
|---|---|---|
| Sponsor case | The sponsor's inputs untouched (tag S) | Shown beside the decision, never as the decision |
| Rebased case | Your method with local values (`market-routing.md`, rebase recipe), tag R | Fallback decision case when market research could not run |
| Market-evidence case | Exit cap and renovated rents set from dated local evidence (`market-research.md`), tag R | **The decision case**: the verdict and headline max bid come from here |

The fictional worked example ships two of these: `assets/examples/juniper-flats-input.json` (sponsor case) and `assets/examples/juniper-flats-market-input.json` (market-evidence case).

## Running the calculator

1. Build an input JSON following `assets/examples/juniper-flats-input.json`. Every input carries a tag and a source (file plus page or cell). Use `amount`, `pct_of_price` or `pct_of_capex` for each all-in line so the max-bid solve rescales price-linked costs. Mark GP fees with `"gp_fee": true`.
2. Run `python3 scripts/gp_underwrite.py deal.json` for markdown tables, or `--json` for raw numbers.
3. Paste the tables into the memo in the fixed section order; add narrative. Do not retype numbers by hand.
4. Exit code 1 means an integrity check failed. Investigate; never tune inputs to turn it green.
5. The calculator's verdict is mechanical. The memo verdict is a judgment that must cite numbers and comps.

Calculator conventions (state them in the memo's calculation trail): annual periods; monthly debt service with IO first; exit on Year N NOI unless `exit_noi_basis` is `forward`; sale proceeds net of sale costs, exit fee and payoff; rent-premium sensitivity removes the stated share of the annual renovation premium, scaled with the income path; timing delay holds T-12 NOI for the delay years then runs the sponsor path; a cash-flow vector with no sign change reports a bound (`floor` for a total loss), never a number.

### Regression on the fictional example (rerun after any change to the script)

| Check | Sponsor case | Market-evidence case |
|---|---|---|
| Levered IRR, total equity, pre-promote | 9.7% | 0.9% |
| Unlevered IRR | 7.5% | 4.4% |
| Year 1 DSCR | 1.33x | 1.21x |
| Exit value | 18,080,000 | 15,540,973 |
| Max bid at 15.0% | 11,886,220 | 10,131,010 |
| Max bid at 20.0% | 10,693,252 | 9,099,793 |
| Mechanical verdict at proposed | GO-AT-PRICE | PASS |
| Integrity checks | all PASS, exit 0 | all PASS, exit 0 |

Drift in any figure means the engine changed. Find out why before shipping.

## LP mode and broker source-audit mode

- **LP mode** (explicit request, or a profile whose seat is LP): `lp-review.md`; headline is LP net IRR after fees and promote.
- **Broker source-audit mode** (explicit request only): `source-audit.md`; audit the offering materials; no verdict, no returns.
