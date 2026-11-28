# Deal input template

Structured record the skill parses out of an OM / offering deck / T-12 / rent roll. Fields marked **[REQ]** block the underwriting math if missing, flag as `[SPONSOR-DATA]` and add to the killer-questions list.

## Source identity

Before intake, record each file's property name, address, unit count, reporting period, version and source page or worksheet. Keep one record per property. Unknown or conflicting identity blocks affected math. Aggregate only when the user explicitly requests a portfolio analysis, after each property reconciles independently.

## Property

- **Deal name:** [REQ]
- **Address:** [REQ]
- **Submarket:** [REQ] (checked against the user's buy box when the deal is in a core market; flagged when it falls outside)
- **Year built:** [REQ]
- **Total units:** [REQ]
- **Unit mix:** studios | 1BR | 2BR | 3BR | 4BR+ [REQ, breakdown]
- **Gross square footage:** (optional)
- **Rentable square footage:** (optional but strongly preferred)
- **Parking:** ratio + type
- **Seismic or structural retrofit status:** required where the city has a mandatory retrofit program for the building's era and construction type

## Basis

Missing inputs remain missing. An explicitly approved scenario is separate from source figures, tagged R (rebased), with its assumption and approval stated; it does not become a verified base case.

- **Purchase price:** [REQ]
- **Negotiated discount from ask:** (optional, colors the sponsor's negotiation skill)
- **Closing costs:** [REQ] (if undisclosed, mark missing; request the source or an explicitly approved scenario)
- **CapEx budget:** [REQ] (broken by category if possible: exterior, common areas, unit interiors)
- **Interest reserve:** (if undisclosed, mark missing; request the source or an explicitly approved scenario)
- **Syndication load / acq fee to GP:** [REQ]
- **All-in basis:** computed = sum of above
- **Per-unit basis:** computed = all-in basis / units

## In-place (T-12) economics

- **Gross Potential Rent (annualized):** [REQ] (or compute from rent roll × 12)
- **Loss to lease:** [REQ if the rent roll shows a gap between market and in-place]
- **Economic vacancy:** [REQ]
- **Concessions:** (optional)
- **Bad debt:** (if undisclosed, mark missing; no automatic percentage)
- **Other income:** (RUBS, laundry, parking, etc.)
- **T-12 OpEx line items:** [REQ, line-by-line if available; if the sponsor gives only a summary %, flag]
  - Management
  - Payroll
  - Admin
  - R&M
  - Utilities
  - Insurance
  - Property tax
  - Security
  - Other
- **T-12 NOI:** [REQ]
- **Entry cap:** computed = T-12 NOI / purchase price

## Pro forma (stabilized)

- **Rent bump by unit type:** [REQ] (for example "1BR: 1,222 to 1,500 = +22.7%")
- **Pilot renovation evidence:**
  - Pilot count: (units renovated pre-close)
  - Pilot CapEx per unit
  - Pilot achieved rent (post-reno)
  - Pilot rent lift %
  - Pilot trended return-on-cost (as claimed by sponsor)
- **Stabilized vacancy:** [REQ]
- **Stabilized OpEx line items:** [REQ, same lines as T-12]
- **Stabilized NOI:** [REQ]
- **Stabilized cap:** computed = Stabilized NOI / all-in basis
- **Yield-on-cost:** computed = same as stabilized cap; report separately for clarity

## Capital stack

- **Loan amount:** [REQ]
- **LTV:** computed
- **Loan type:** (agency, bank, bridge, HUD, etc.)
- **Rate:** [REQ] (fixed or floating, if floating, note index + margin)
- **IO period:** [REQ if applicable]
- **Amortization:** [REQ]
- **Term / maturity:** [REQ]
- **Prepayment:** (yield maintenance? defeasance? open?)
- **DSCR at close required by lender:** [REQ]
- **Equity raise size:** [REQ]
- **Equity committed to date:** [REQ]
- **Equity remaining to raise:** computed
- **GP co-invest amount:** [REQ]
- **GP co-invest %:** computed = GP co-invest / total equity

## Structure (LP economics)

- **Preferred return:** [REQ]
  - Rate
  - Compounding: yes / no
  - Accumulating: yes / no
- **Promote table:** [REQ]
  - Split up to first hurdle
  - Split above first hurdle
  - Split above second hurdle (if any)
  - Any catch-up provisions
- **Fees:**
  - Acquisition fee (% of purchase or gross deal value)
  - Asset management fee (% of collected revenue or invested equity, annual)
  - Disposition fee (% of sale price)
  - Refinance fee (if applicable)
  - Loan guarantee fee (if GP is guaranteeing recourse, this is real work; not free)
- **Hold period:** [REQ]
- **Refi assumption:** yes/no + timing + assumed cash-out
- **Distribution cadence:** monthly / quarterly / annual [REQ]
- **Minimum LP investment:** [REQ]
- **LP class structure:** single class / A+B / etc.

## Sponsor

- **GP entity name:** [REQ]
- **Principals:** [REQ] (name, role, prior background)
- **Currently under management:** units + geo [REQ]
- **Syndicated units:** count [REQ]
- **Prior deals in same submarket:** count + list [REQ]
- **Prior full-cycle deals:** count + list with LP IRR / EM / hold [REQ, if withheld, that's a finding]
- **Recent capital calls (past 5 years):** count + reasons [REQ]
- **LP reference contacts:** names + relationship [REQ]
- **Fund vs syndicate:** [REQ]
- **Any pending or past litigation:** [REQ]

## Market inputs (pulled by the skill, not the sponsor)

- **Sale comps (3-5):** address, sale date, price, price/unit, cap rate, source (data provider, broker or public record)
- **Rent comps (3-5 per cohort, original and renovated):** unit type, achieved or effective rent, source
- **Replacement cost estimate:** per-unit for the submarket + vintage
- **Submarket rent growth (last 3 years, annualized):** source
- **Submarket vacancy (last 12 months):** source
- **Current debt pricing (index plus spread) for the DSCR calc:** verified at runtime, do NOT hardcode

## Fallback: when the sponsor sent only a teaser

If the OM is a summary teaser only (no T-12, no rent roll), model with these fields populated at best-effort from the teaser, and flag EVERY OTHER field as `[SPONSOR-DATA]`. Do NOT interpolate. Every `[SPONSOR-DATA]` flag becomes an entry in the killer-questions list.

Minimum viable inputs for a first-pass memo:
- Property basics (name, address, units, vintage)
- Purchase price + CapEx (compute all-in basis)
- Sponsor-stated pro forma NOI (mark as `[SPONSOR-DATA]`, cannot verify without T-12)
- Sponsor-stated LP IRR + EM + CoC (mark as `[SPONSOR-DATA]`, recompute independently)
- Debt terms
- Preferred return structure
- Sponsor identity

Everything else = killer questions.
