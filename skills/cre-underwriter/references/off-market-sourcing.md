# Off-market sourcing and lead verification

Use when the user asks for deals that are not on the market (distressed, lender-owned, court-controlled) in a metro, or wants leads to sit beside an underwriting.

This is research from public records only. It never contacts anyone and never replaces underwriting.

## Hard limits

- **Never contact** owners, lenders, special servicers, trustees, receivers, brokers or debtors' counsel. A lead's next step is written for the user to take; Claude does not send it.
- Public sources only, unless the user has authorized a paid or logged-in source in this workspace. Do not scrape social networks.
- Load the metro's market file first (`market-routing.md`). If none exists, build it before sourcing, since indicative values come from it.

## Sources that work

| Signal | Where | What to pull |
|---|---|---|
| CMBS special servicing | Trustee and servicer reports, CMBS news sites, SEC EDGAR filings for the securitization | Loan balance, special servicer, transfer date, delinquency, latest appraisal, servicer commentary |
| REO held by trusts | REO lists from trustee reports; county deed records showing a trust or its holding LLC as grantee | Foreclosure or deed-in-lieu date, holding entity, appraisal |
| Chapter 11 | Federal court docket search by debtor or property name | Case number, court, lender, sale motion or bid procedures, plan, dismissal or relief-from-stay deadlines |
| Foreclosure postings | County clerk or trustee foreclosure posting lists | Property, lender or trustee, sale date |
| County deed records and assessor | County clerk deed search; assessor parcel pages and public GIS endpoints | Current owner of record, deed date and grantee, assessed value, acreage, account number |
| Lender-owned holding LLCs | Deeds and the state entity search for LLCs named after a lender, a CMBS trust or "REO" | Who actually controls a sale |
| Distress news | Commercial real estate trade press and local business journals | Named portfolios in trouble, receiverships, lender takeovers |
| Rents and photos | Listing portal property pages (live, not cached) | Asking rents, concessions, a public photo for the lead card |

When subagents are available, run 2 to 3 research passes in parallel (for example one on CMBS and trustee data, one on bankruptcy and foreclosure dockets, one on deeds, assessor records and news), each returning candidate leads with source URLs. Merge, deduplicate by address and parcel, then verify.

## Verification rule (before any lead is shown)

1. **Verify against a primary record.** Every lead is checked against at least one of: the recorded deed, the court docket, the trustee or servicer report, or the assessor record. News and listing sites are pointers, not proof.
2. **Confirm it is still available.** Check the latest deed and docket entry. Anything sold, refinanced, dismissed or resolved, or with no primary record newer than about 6 months, moves to the **watch list** with the reason (for example "Sold in the last quarter; use as a comp").
3. **Name who controls a sale.** Owner of record, lender, special servicer, receiver, trustee or bankruptcy court, from the primary record. If control is unclear, say so in the flags.
4. **Light preview only.** Each lead carries: facts (units, year built, assessed value, debt or foreclosed loan, acreage, asking rents), the controller, an indicative value range from the market file (labeled "indicative value", per `model-integrity-gates.md` Defect 7, never a bid), one next step, and its sources with URLs. No underwriting, no max bid, no returns.

## Lead record

```json
{"name": "", "address": "", "units": "", "signal": "", "controller": "", "fit": "High | Medium | Low",
 "facts": [["Units / built", ""], ["Assessed value", ""], ["Debt or foreclosed loan", ""], ["Acreage", ""], ["Asking rents", ""], ["Indicative value", ""]],
 "why": "", "flags": [""], "next": "", "sources": [["label", "https://..."]]}
```

## Output

- A lead table or cards, ranked by fit against the user's buy box, each with its sources.
- A watch list: property, units, reason it is not a lead now.
- One line on method: sources searched, retrieval date, and "No owner, lender or servicer has been contacted."
- Lead count and total units are counted from the verified list, not estimated.
