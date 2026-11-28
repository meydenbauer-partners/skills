# Market file template (copy to `markets/<metro>.md`)

Build one file per metro before underwriting a deal there (`../market-routing.md`, step 0 item 5). The goal is the same local evidence set every time; only the sources change. Copy the skeleton below, fill every line with a dated, sourced observation or write "not found" with what was searched, and save it. `example-millbrook.md` is a fully fictional filled-in example.

## Source checklist (about 10 to 15 search or scrape credits)

1. **Quarterly market report:** search `"<city> multifamily market report Q<n> <year>"` and `"<metro> apartment market report <year> cap rate"`. Prefer reports from national brokerages with local offices and from local brokerages. Extract cap rates by vintage or class, vacancy, asking rent and named sales.
2. **Named sales:** search the local business journal and broker news releases for apartment sales in the last 18 months. Record units, year built, price, price per unit, cap rate if stated, date and source.
3. **Distress pricing:** CMBS and trustee reports, REO and auction results for the vintage. Label it distress pricing; it is context, not a market comp.
4. **Rents:** scrape the subject's own leasing site and 4 to 8 nearby buildings of similar vintage, split into original-condition and renovated cohorts; record SF, baths, laundry and concessions.
5. **Taxes:** find the county assessor parcel page, the full stacked rate (county, city, school district, special districts) and the reassessment rule on sale. Check which taxing city the parcel sits in; a mailing address can name a different city.
6. **Rent and landlord-tenant law:** government-source search for the state's rent cap or preemption, and the city for local ordinances (notice periods, relocation assistance, registration).
7. **Insurance:** bound quote if offered; otherwise broker surveys and agency data, adjusted for construction, age, life safety and regional hazards (wildfire, coastal wind, hail, flood). Check the flood zone at several points inside the parcel, not just the address point.
8. **Operating costs:** state housing finance agency data, CMBS averages for the metro, industry surveys. Note the vintage of the data and grow it for inflation.
9. **Debt:** current bridge and agency spreads, leverage, and when agency debt becomes available (occupancy and seasoning tests).

## When evidence is thin

- Widen the radius or the vintage band and say so.
- Carry exit cap, renovated rent and vacancy judgments below 90% confidence.
- Ask the user or the broker for local comps in the killer questions.
- Never fill a gap with another metro's numbers.

## Skeleton

```
# Market file: <metro>, <state>

v1, built <date> from <deal>. Re-verify every figure on each run; dates below are when it was observed.

## Sources that worked
| Evidence | Source | Observation (dated, V or U) |
|---|---|---|
| Cap range by class and vintage | | |
| Metro cap and price per unit | | |
| Submarket vacancy and rent | | |
| Metro rent trend | | |
| Sale comps (18 months) | | |
| Distress pricing | | |
| Rents (original and renovated) | | |

## Taxes
- Reassessment rule on sale:
- Stacked rate for the subject's taxing jurisdictions:
- Assessor value for the subject parcel:
- Protest or appeal path:

## Operating costs (this vintage)
- Insurance per unit, plus flood:
- Controllable opex per unit:
- Management fee range; reserves per unit:

## Law and debt
- Rent cap or preemption; local ordinances:
- Transfer taxes and customary closing costs; sale costs:
- Bridge and agency terms:

## Calibration lessons
- Anything that surprised you on this deal and will matter on the next one.
```

## Calibration lessons that apply in most metros

- Old lender or CMBS underwriting goes stale fast: taxes and insurance can roughly double within a few years. Do not reuse old expense ratios.
- In states that do not disclose sale prices, priced comps are scarce. Say so and lean on broker surveys and recorded loan amounts, labeled.
- Test exit value per unit against the local stabilized range for the vintage, not only the cap rate.
