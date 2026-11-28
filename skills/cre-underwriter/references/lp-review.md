# LP review workflow

Use when the user is evaluating investing as an LP in another sponsor's deal (explicit request, or a profile whose seat is LP). The headline is the LP's net IRR after fees and promote. The non-negotiable gates in SKILL.md apply in full.

The phases below also feed GP-buyer mode: there, replace LP returns with project returns before promote and add the GP outputs in `gp-buyer-workflow.md`.

## Phase 0: scope and buy-box calibration

**Property identity and isolation gate.** Build a source manifest for every supplied file: property name, address, unit count, reporting period, document version and source page or worksheet. Assign each input to that property record. Multiple attachments do not imply one deal. Keep assets and their financials separate unless the user explicitly requests a portfolio analysis; even then, reconcile each property independently before aggregation. Conflicting or unknown identities block affected calculations until resolved.

1. **Confirm which deal.** Read back property name, unit count and address in one line before proceeding.
2. **Confirm the lens.** LP lenses: the user investing personally, a third party the user is advising, or a firm investing passively with another sponsor. The lens changes the headline returns, the sensitivity set and the killer questions.
3. **Read the user's buy box** from the profile (if the deal is in a core market). Pull the submarket thesis, basis-gap threshold and opex realism range that apply. No buy box: say the deal was screened without one.

## Phase 1: deal intake

Read `../assets/deal-input-template.md` for the record schema. Required buckets: property, basis, in-place economics, pro forma, capital stack, structure (pref, promote, catch-up, fees, hold, cadence, minimum), sponsor. If the sponsor shared only a teaser with no T-12, flag every missing required field, populate best-available values from the teaser, mark those cells `[SPONSOR-DATA]`, and do not hide the gap. Never invent opex. If a sponsor discloses only stabilized opex as a percentage of revenue, that is the finding; score down for opacity.

## Phase 2: basis and pilot-rent tests

**Basis test.**
1. Per-unit basis = all-in basis / units. All-in = price + closing + capex + interest reserve + syndication load.
2. Pull 3 to 5 sale comps in the same submarket, vintage within about 10 years, same class. Prefer trades in the last 12 months; nothing older than 18 months supports a verdict (`market-research.md`).
3. Basis gap = (comp median per unit - deal per unit) / comp median per unit. Under 25% means the sponsor is paying market-ish and the value-add story has to work harder.
4. Replacement cost check from a dated local source. A basis under about 35% of replacement cost is a structural advantage; over about 70% is not.

**Pilot-rent test.**
1. If a pilot batch exists: raw return on cost = (achieved rent lift x 12) / renovation cost per unit. If the sponsor quotes a much higher "trended" figure, ask for the breakdown (operating lifts, reduced concessions, tax effects). Flag it if they cannot give one.
2. Test whether the pilot generalizes. A pilot on a small share of units, or on the freshest turns, may not hold for the rest.
3. Test the market rent ceiling against the actual business plan: separate comp sets for original-condition and renovated units, matched on bedrooms, size, vintage, amenities and finish scope. Listing asking rents are not achieved rents. Use OM photos only for what they show, with page references.

## Phase 3: opex compression and returns

**Opex compression test.** For each line the sponsor claims to cut:

| Line | Realism check |
|---|---|
| Management and payroll | Justified when moving from third-party to in-house management at real scale; not without an operating platform |
| Admin | Justified when the T-12 holds one-time legal or lease-up costs; not "we will be more efficient" |
| Property tax appeal | Justified when the assessment is above comparable assessments and the sponsor names an appeal firm and expected rate |
| Security | Small savings are usually fine; ask for the plan |
| Insurance | Rarely reducible; flag a flat or falling insurance line |
| Repairs and maintenance | Rarely falls on a value-add; usually rises after capex |

Compute the opex roll-down from T-12 to stabilized and compare it to the local range in the market file. Sensitize at the local midpoint and the top of the range.

**Returns math** (`underwriting-math.md`): entry cap on T-12 NOI; stabilized cap on all-in; DSCR at close and stabilized against the verified lender covenant; LP IRR for both a sale exit and a refi-and-hold path; equity multiple; cash-on-cash by year; preferred return waterfall applied before promote, with the promote drag on LP IRR.

**Sensitivity grids.** Rent lift x exit cap (base, +50, +100 bps), and opex x timing to stabilization. Every cell computed. If a cell goes negative, show it.

## Phase 4: sponsor diligence and memo

**Sponsor diligence checklist.**
- Track record: for at least 2 prior deals in the same submarket, purchase price, sale price, LP IRR, LP multiple, hold. Refusal to share is a finding.
- Reference calls: 2 prior LPs (distributions on time, capital calls, communication, would they reinvest). Draft the questions; the user makes the calls.
- Alignment: GP co-invest as a share of total equity. Under 5% is thin; 10% or more is strong.
- Fee stack: total sponsor fees as a share of the equity raise. Over about 8% (acquisition plus asset management over the hold plus disposition) means the sponsor earns a lot ahead of LPs.
- Fund vs single-asset syndicate, and what that means for the user's position.

**LP memo layout.**
1. Executive verdict: PASS, CONDITIONAL PASS, PASS-BUT-SIZE-DOWN or NO, with 3 reasons and the confidence.
2. Deal snapshot table.
3. Basis test.
4. Pilot-rent test.
5. Opex compression test, line by line.
6. Returns table: sponsor case, rebased case, bear case side by side.
7. Both sensitivity grids.
8. Sponsor diligence.
9. 3 killer questions, each pointing to a line in the OM the memo could not verify.
10. Calculation trail.

Output rules: `output-format.md`.

## Phase 5: verification before declaring done

1. DSCR meets the verified lender covenant on the lender's qualifying cash-flow basis; every figure tagged; entry cap struck off trailing NOI; IRR struck off equity from a dated cash-flow vector.
2. Sponsor reconciliation: your base-case IRR vs the sponsor's stated IRR. Inside 100 bps, say so. Outside it, name the specific methodological difference.
3. Downside bites: the bear case is allowed to fail.
4. Verdict reachable: record the input set that produces a NO.
5. Comp completeness: at least 3 sale comps and 3 rent comps, cited with source and date, none older than 18 months.
6. No placeholders. `[SPONSOR-DATA]` only if it also appears in the killer questions. A sponsor's own quoted "TBD" stays verbatim, tagged S, and goes in the killer questions.
7. Killer questions specific: no "tell us more about the market".

If any fail, report what is incomplete. Do not round up to done.

## Failure modes to watch for

1. **No T-12.** Model with `[SPONSOR-DATA]` flags and move the questions to section 9.
2. **Basis gap is real but so is the capex.** Always compute the all-in basis, not just the price.
3. **"Trended" return on cost is not raw rent lift.** Ask for the breakdown.
4. **Opex compression ignores insurance.** A flat or falling insurance line is a red flag in most markets today.
5. **Listing evidence is not achieved rent.**
6. **Non-accumulating pref** means unpaid pref does not roll forward; a worse LP position than cumulative.
7. **A two-year hold on a value-add is aggressive.** Sensitize timing to Year 3.
