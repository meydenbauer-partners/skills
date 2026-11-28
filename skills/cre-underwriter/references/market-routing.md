# Market routing: locate the building first

Every number that depends on place (cap rates, rents, vacancy, operating costs, taxes, insurance, rent law, sale comps) must come from the building's own market. A cap rate from one metro applied to a building in another, or one city's rents applied to a suburb, makes the whole memo wrong while every formula still checks. This file runs before intake.

## Step 0: scope and location

1. **Asset type.** This skill underwrites multifamily apartments (5 or more units; garden, mid-rise, high-rise, mixed-use with residential as the main income). For anything else (office, retail, industrial, hotels, single-family, land, senior housing with care services), say it is outside this skill's scope and stop. Mixed-use: underwrite the apartments and flag the commercial income separately as unverified.
2. **Locate.** From the OM, rent roll or PPM, record street address, city, county, state and metro. If they conflict, stop and ask. Write the result as the memo's first line: "Market: <city>, <county>, <state> (<core market or outside core>)."
3. **Route.**

| Route | When | Market file | Buy box |
|---|---|---|---|
| Core market | The metro is one of the target markets in the user's profile | `markets/<metro>.md` | The user's buy box applies |
| Same state, outside core | Another metro in a state the user already invests in | `markets/<metro>.md` | Does not apply unless the buy box says so; state law does |
| Outside core | Any other location | `markets/<metro>.md` | Does not apply |

No profile yet: every deal is routed by location alone and no buy box applies.

4. **Never borrow across markets.** Do not carry one metro's cap rates, rents, expense ratios, buy-box thresholds or vintage preferences into another metro's deal. Statewide items (state rent-cap law, state transfer or excise tax) apply across the state; city ordinances apply only inside that city.
5. **No market file yet: build one before underwriting.** If the building's metro has no file in `markets/`, build it first, then underwrite. Use `markets/market-file-template.md` for the structure and the source checklist; `markets/example-millbrook.md` is a fully fictional filled-in example. The file must cover:
   - cap rates for the vintage and class from current broker reports, with the report and period;
   - priced sale comps within 18 months (price, units, year built, per unit, date, source), plus distress pricing where it exists;
   - rent comps on the subject's own unit mix, original and renovated cohorts kept apart;
   - the full stacked property tax rate by jurisdiction (county, city, school district, special districts) with the assessor's current value for the subject parcel and the reassessment rule;
   - insurance per unit, including the flood zone checked at several points inside the parcel;
   - state or agency operating expense data (housing finance agency, CMBS averages, industry surveys);
   - current debt terms (bridge and agency spreads, leverage, when agency debt becomes available).
   Save it as `markets/<metro>.md` with the header line "v1, built <date> from <deal>", date every observation, and tell the user the file exists. In Claude Code, save it inside the skill folder or next to the deal files, whichever the user prefers (ask once, recommend next to the deal files). In Claude.ai, give it to the user as a download so they can add it to their Project. Never fall back to another metro's numbers; a gap stays a gap, labeled, with confidence below 90%.
6. **Thin data lowers confidence.** If fewer than 3 relevant sale comps or 3 renovated rent comps exist within 18 months and a sensible radius, say so and carry the affected judgments below 90% confidence.

## Rebase recipe (same method everywhere, local values)

The rebased case replaces sponsor assumptions with local evidence. The method is fixed; the values come from the building's market. Where the user's own model or profile sets a house rule (for example a minimum vacancy or a reserve per unit), use the stricter of the house rule and this recipe and say which applied.

| Input | Rebase rule | Typical source |
|---|---|---|
| Exit cap | Latest local cap rate for the building's vintage and class, plus 0 to 25 bps for hold-period drift. Never below the going-in cap on normalized NOI unless a dated local sale proves it | Local quarterly broker reports; recent local sales |
| Vacancy and credit loss | The higher of local vacancy for the class and the property's own trailing stabilized loss; floor 5% | Local reports; rent roll and T-12 |
| Rent growth | Local forecast or trailing 3-year average; capped by state or city rent law for in-place tenants | Local reports; statute |
| Expense growth | Equal to rent growth unless local data says otherwise (no built-in margin expansion) | T-12 trend; local reports |
| Operating costs | Property manager's own budget if supplied; otherwise trailing actuals adjusted for known changes; check per-unit totals against local norms | Manager budget; T-12 |
| Renovated rents | Midpoint of local renovated comps, matched for unit size, baths and in-unit laundry | Live listings; signed renovated leases |
| Taxes | Reassessed at purchase price where the jurisdiction reassesses on sale. Where it does not, start from the assessor value and show a protest to price plus capex as a labeled assumption (`model-integrity-gates.md`, Defect 7) | County assessor; stacked rate by jurisdiction |
| Insurance | Bound quote if available; otherwise local or national per-unit benchmark adjusted for construction, age and life safety | Broker surveys; industry surveys |

The market-evidence case uses the same method with the most conservative supported local values. The sponsor case keeps the sponsor's inputs untouched.

## Checks by route

- **Core market:** apply the user's buy box (submarket theses, basis thresholds, red flags) from their profile or uploaded file. Check city ordinances (rent-increase notice periods, relocation assistance, registration) with a government-source search on each run rather than from memory.
- **Same state, outside core:** no buy-box thresholds unless the buy box covers the metro. State rent law still applies (verify the current year's limit).
- **Outside core:** load or build the metro's file. Check state and city rent law, tax reassessment and protest rules, transfer taxes, and insurance conditions (for example coastal wind, wildfire, hail or flood zones). In states that do not disclose sale prices, expect few priced comps and say so.
