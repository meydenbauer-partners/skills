# Live market research (sale comps, cap-rate surveys, rent comps)

Use this file in GP-buyer mode section 10 and whenever a memo needs market support for price, exit cap or renovated rent.

## 1. Connector order (use what is authorized and actually connected)

Check which research tools are present in this session before planning. A tool listed in a catalog but not connected is not available. Do not install tools or buy subscriptions to finish a comp set.

1. **Firecrawl (recommended single connector)** (`firecrawl_search`, `firecrawl_scrape`, `firecrawl_gov_search`): search, live listing pages, JS-heavy sites, PDFs and statutes. For structured extraction use `formats: ["query"]` with a targeted question, or `formats: ["json"]` with a schema (unit type, beds, baths, SF, asking rent, concession, fees, date). Use `maxAge: 0` for live listings and concessions so a cached copy is not mistaken for today's offer. Use `firecrawl_gov_search` with a state jurisdiction (for example `us-wa`) for rent-cap and landlord-tenant law.
2. **Exa** (`web_search_exa`, `web_fetch_exa`): optional discovery when connected; cheaper for broad searches.
3. **Built-in web search and fetch**: fallback when neither connector is available or both fail.
4. **No connector available:** say so in section 10, list the evidence that is missing, and ask the user for comps (their broker's comp set, a CoStar export, recent appraisals). Never invent a comp, a cap rate or a rent.

Do not use credentials, paid databases or logged-in sessions unless the user has authorized that access in this workspace. Do not scrape social networks.

**Credit cap.** Before any metered run, state the estimated credits (pages times per-page cost; structured `json` or `query` extraction costs more than plain markdown). Stay under about 40 Firecrawl credits per deal unless the user approves more. Prefer one Exa search plus targeted fetches over broad crawls. Stop when the evidence is sufficient.

Exa and Firecrawl in Claude.ai need the user to connect those connectors in their own workspace. Core underwriting of uploaded files works without them.

## 2. Query patterns that work

| Evidence | Query pattern | What to extract |
|---|---|---|
| Broker quarterly market study | `"<broker> <market> multifamily market report Q<n> <year> pdf"` (national brokerages with local offices, local brokerages, research firms) | County or submarket average cap rate, price per unit, vintage band caps, period covered |
| Local sale articles | `"<city> apartment sale <year> units sold" site:<local business journal>` | Property, units, vintage, price, price per unit, buyer, date, stated cap |
| Subject's own leasing site | property name plus "apartments" or the domain in the OM | Live asking rents by plan, specials (months free, look-and-lease credits), fees; compute effective rent |
| Neighborhood listing pages | Listing portal neighborhood or ZIP pages for the subject's beds and vintage | Separate unrenovated and renovated cohorts; finishes from photos |
| Public records | county assessor, tax appeal decisions, recorded deeds | Verify broker comp price, date and parties |
| Manager's other buildings | the property manager's nearby renovated assets (from its capability deck) | Live renovated rents, unit SF, concessions; strong comps because the same manager underwrites both |
| Rent-cap law | government-source search on the state code plus the agency page with the current year's limit | Cap formula, current-year limit, vacancy reset, exemptions by building age |

Worked effective-rent example (fictional figures): a 2x1 asks 1,395 with 1 month free plus 500 off on a 12-month lease. Effective monthly rent = (1,395 x 12 - 1,395 - 500) / 12 = 1,237. Compare 1,237, not 1,395, to the sponsor's renovated rent. If the comps' effective rents sit below the sponsor's renovated rent, the renovation premium is the swing input.

## 3. Evidence rules

1. **Label every comp V or U.** V = verified at the original source (listing page, recorded deed, assessor record, published study you opened). U = unverified (secondhand, cached, broker-only, inaccessible). Only V comps support a verdict; U comps can only be sensitivities.
2. **Record URL and retrieval date** for every comp and survey figure, plus the period the source covers.
3. **Listing rent is not a signed lease.** Keep advertised asking rent, effective rent and achieved or rent-roll rent in separate columns.
4. **Effective rent only with known concession terms.** Formula: (asking x lease months - concession value) / lease months. If the lease term or concession amount is unknown, show asking rent and write "effective rent unknown".
5. **Keep original and renovated cohorts separate.** Match beds, baths, SF, vintage and finishes. Do not use a renovated comp to support an unrenovated rent or the reverse.
6. **Flag mismatches.** New construction (built in the last 10 years), in-unit washer and dryer when the subject has none, structured parking, amenity packages, or a different location tier. Exclude or adjust with stated evidence; never invent adjustment percentages.
7. **Sale comps within 18 months** of the memo date. Older trades only as context, labeled.
8. **Cap rates on a consistent NOI basis.** A survey cap, a broker cap and a trailing cap are different things; say which each is.
9. **Deduplicate** cross-posted listings.
10. **Disclose gaps.** If fewer than 3 V comps exist for a cohort, say so and mark the comp gate incomplete.

## 4. Comp table shapes (at most 7 columns each)

Sale comps:

| Property and address | Date | Units / vintage | Price per unit | Cap and basis | V/U | Source and retrieved |
|---|---|---|---|---|---|---|

Rent comps (one table per cohort: original condition, renovated):

| Property and plan | Beds / SF | Asking rent | Concession | Effective rent | V/U | Source and retrieved |
|---|---|---|---|---|---|---|

Cap-rate surveys:

| Source and period | Geography | Average cap | Vintage band | Price per unit | V/U | Retrieved |
|---|---|---|---|---|---|---|
