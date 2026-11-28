# Underwriting math: deterministic formulas

All formulas below. No approximations. Every calc in the memo cites the exact formula it used.

## 1. NOI build

```
Gross Potential Rent (GPR) = Σ (units[i] × market_rent[i] × 12)
Loss to lease            = GPR × loss_to_lease_pct
Vacancy loss             = (GPR - Loss to lease) × vacancy_pct
Concessions              = (GPR - Loss to lease) × concessions_pct
Bad debt                 = (GPR - Loss to lease) × bad_debt_pct
Effective Gross Income (EGI) = GPR - Loss to lease - Vacancy loss - Concessions - Bad debt + Other income
Operating Expenses (OpEx)    = Σ line items (management, payroll, admin, R&M, utilities, insurance, tax, security, etc.)
NOI                          = EGI - OpEx
```

**In-place (T-12) NOI** uses actuals. **Stabilized NOI** uses pro forma at the year the sponsor claims full lease-up + full rent bumps hit.

## 2. Cap rate

```
Entry cap        = T-12 NOI / Purchase price
Stabilized cap   = Stabilized NOI / All-in basis
Exit cap         = Year N NOI / Sale price
```

**All-in basis** = purchase price + closing costs + CapEx budget + interest reserve + syndication load. NOT just purchase price.

**Yield-on-cost** = Stabilized NOI / All-in basis. Should exceed exit cap by at least 100 bps for the deal to make sense (that spread IS the value-add gain).

## 3. Debt service + DSCR

```
Monthly payment (amortizing) = P × (r/12) × (1 + r/12)^(n×12) / ((1 + r/12)^(n×12) - 1)
  where P = loan principal, r = annual rate, n = amortization period in years

Monthly payment (IO period)  = P × r / 12

Annual debt service = monthly payment × 12

DSCR at close       = T-12 NOI / annual debt service
DSCR stabilized     = Stabilized NOI / annual debt service
```

**Lender basis and minimum:** use the required DSCR and qualifying cash flow in the actual lender terms. A lender may use adjusted underwritten net cash flow rather than reported NOI. Fannie Mae defines DSCR as underwritten NCF divided by annual debt service; do not substitute a generic lender threshold for verified terms. [Fannie Mae guide](https://mfguide.fanniemae.com/node/3781).

**Common screen:** stabilized DSCR at or above 1.35x. Below that, one bad quarter can freeze distributions. Use the buyer's own floor from the profile when it has one.

## 4. Cash-on-cash (CoC)

```
Year k CoC (LP)  = Year k LP distributions / LP capital contributed
Stabilized CoC   = Year 2 (or stabilization year) LP CoC
```

Do NOT annualize a partial Year 1 CoC to make it look higher.

## 5. Equity multiple (EM)

```
Equity Multiple (LP)  = Total LP distributions over hold (incl. sale proceeds) / LP capital contributed
```

A high multiple on a short hold implies a very high annualized return. It is only credible if the refi and sale hit as planned.

## 6. LP IRR

For LP cash flows `CF_0` (contribution, negative) through `CF_N` (final distribution incl. sale proceeds):

```
IRR is the r that solves:  Σ CF_t / (1+r)^t = 0  for t = 0..N
```

Use a validated IRR solver for equal-period cash flows; use XIRR with actual dates for irregular timing. The search domain must include negative returns above -100%. Before bisection, verify finite endpoint NPVs with opposite signs. If no valid bracket exists, report unresolved or a search boundary, never a boundary as a solved return. Multiple cash-flow sign changes can produce multiple roots; disclose ambiguity. Verify the reported root by substituting it into the same dated cash flows and confirming NPV is approximately zero.

For dated irregular cash flows, see [Microsoft XIRR documentation](https://support.microsoft.com/en-us/excel/functions/xirr-function).

**Two scenarios required:**
- **2-year hold + full sale** at Year 2 exit
- **2-year hold + refi at Y2 + continued hold to Y5** (some GPs pitch refi-and-hold to inflate IRR)

Report both.

## 7. Preferred return waterfall

**Example structure:** 5% pref, non-compounding, non-accumulating.

**Non-compounding** = pref calculated on original LP capital each year, not on prior-year unpaid pref.
**Non-accumulating** = if you don't pay pref this year, it doesn't roll forward. LP loses that year's pref.

Waterfall (typical shape):
```
Tier 1, LP pref (5% on unpaid contributed capital, non-compounding, non-accumulating)
Tier 2, Return of LP capital
Tier 3, Return of GP capital (co-invest)
Tier 4, Promote split (typically 70/30 LP/GP or 80/20 LP/GP up to a hurdle, then 50/50 above)
```

**Ask for the specific promote table** if the OM shows only "we split above pref." Silence on this = red flag.

**Compute the promote drag on LP IRR:** if the base-case gross deal IRR is 35% and LP IRR is 31%, the sponsor is capturing ~4 points of IRR value = a lot of upside on a 2-yr hold.

## 8. Sensitivity grid construction

Two grids required (both in the memo):

**Grid A, Rent lift × Exit cap:**

|  | Rent lift -10% | Rent lift base | Rent lift +5% |
|---|---|---|---|
| Exit cap +50 bps | | | |
| Exit cap base | | **sponsor base** | |
| Exit cap +100 bps | | | |

Cell values = LP IRR / Equity Multiple. Include base, +50 bps and +100 bps exit caps; an upside compression row is optional and cannot replace these downside cases.

**Grid B, OpEx × Timing to stabilization:**

|  | Stabilize Y2 | Stabilize Y3 | Never stabilize |
|---|---|---|---|
| OpEx as the sponsor states | | | |
| OpEx at your rebased level | | | |
| OpEx at the bear level (top of the local range) | | | |

Set the rebased and bear opex levels from the building's market file and its own T-12, never from another market's ratios.

**Every cell computed.** If a cell would produce a negative LP IRR, show it, that's the point.

## 9. Refi assumptions (when the sponsor pitches refi-and-hold)

```
Refi proceeds = min(loan_to_value_max × stabilized value, NOI / (required_minimum_DSCR × annual debt service constant))
Net distributable refi cash = refi proceeds - existing loan payoff - closing costs - reserves
Cash to LP at refi = LP allocation of net distributable refi cash under the agreed waterfall
```

**Common sponsor sleight of hand:** claiming an LP CoC bump from refi proceeds while not modeling higher post-refi debt service on the same NOI. Always re-run DSCR on the new debt. Compare refi DSCR with the verified lender minimum; use the lender's qualifying NCF in place of NOI where required.

## 10. Owner-level IRR vs LP IRR

If the user is investing personally and asks for an after-tax view, apply their own tax profile (they supply it; never assume one):
- Depreciation pass-through (cost segregation on Year 1 typically 20-30% of basis)
- QBI deduction eligibility
- Passive loss limitations (unless RE professional status)
- Recapture at sale

Report both **fund-level LP IRR** (deal returns) and **after-tax LP IRR at the user's stated rate**. The gap is often 300 to 500 bps. This is arithmetic, not tax advice; tell the user to confirm with their tax adviser.

**For a sponsor or fund lens:** report fund-level only. Each LP has their own tax situation.

## 11. Break-even and downside scenarios

Two additional calcs (not in the sensitivity grids, but in the memo body):

- **Break-even occupancy:** at what physical occupancy does DSCR = 1.10x (loan covenant floor)? Compare it to submarket historical vacancy in downturns.
- **Break-even rent bump:** what rent lift is required on the non-pilot units for the LP to break even (EM ≥ 1.0x, IRR ≥ 0%)? If break-even rent lift is below the sponsor's pro-forma, there's LP margin of safety. If above, the deal has zero margin of safety.

## 12. Sanity checks (run before finalizing)

- **IRR and EM use the same LP cash-flow vector and timing.** Do not infer an EM range by multiplying IRR by hold years. For annual cash flows with a single initial outflow and subsequent nonnegative distributions, use the ordered bounds `min(EM^(1/hold)-1, EM-1)` and `max(EM^(1/hold)-1, EM-1)` from `model-integrity-gates.md`. Mid-hold capital calls or irregular dates require checking the actual cash flows and applicable bound conditions; do not apply the simple bracket blindly.
- **Annual debt service = NOI / DSCR.** Reconcile a mismatch to reporting period, NOI basis and loan terms before asserting an arithmetic error. For NOI 120, required DSCR 1.20 and annual debt service constant 0.10: maximum debt service is 100 and DSCR-limited principal is 1,000.
- **Sum of LP distributions across the hold, plus final sale proceeds, divided by contribution = EM.** Trivial identity, check it.
- **Entry cap should exceed lender debt constant.** If entry cap is 5% but debt is 6.5% amortizing (~7.5% debt constant), the deal is negative-leverage at close, only works if the value-add gets you well above the debt constant fast.
