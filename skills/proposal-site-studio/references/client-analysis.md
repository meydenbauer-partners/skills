# Client analysis

Goal: enough sourced understanding of the client to write a page about THEIR business, mapped to the SELLER's services.

## Sources, in order of trust

1. Documents the user gives: Gamma or deck exports, Notion pages, call transcripts, emails, notes. These outrank the web. Distinguish what the client said (confirmed) from the seller's own prep (hypothesis).
2. The client's website: home, about, products or services, careers, press, partner or distributor pages, footer links, legal pages.
3. Public third parties: press releases, partner announcements, store or directory listings, Wikipedia, official social profiles. Date every fact.
4. Site technology clues: generator meta tags, script and CDN domains, verification tags, careers-site vendor, e-commerce or booking platform, help-desk widgets.

Use a scrape tool for pages that need JavaScript. Stop when each section has enough evidence; do not crawl everything.

## Classify

- **Client type:** B2B, B2C, B2B2C, nonprofit or public sector; ownership (family, PE-backed, public, cooperative, employee-owned) when published.
- **Industry and model:** how they sell (distributors, retailers, direct, marketplace, field sales, partners) and their main teams.
- **Fit to the seller:** which seller services meet which visible needs. Pick 3 to 4 teams or channels where a first win is realistic.

Then choose the section pack: the seller's `seller_type` by default; switch only when the user or the evidence says otherwise.

## Worked examples

Each tab gets ONE real example: a named public account, partner, product, campaign or event, with dated sources. Contacts by public role only (team pages, press releases, store directories), never from scraped personal profiles, and never guessed emails. If no public person exists, address the draft to a role. Mark everything illustrative that is not sourced.

## Systems we know about (required, never drop)

List every system, platform or tool named in ANY source, including the user's documents:

| Status | When |
|---|---|
| `confirmed` | The client or their documents state it. |
| `public` | Visible in public sources or site technology (say which). |
| `not_established` | Expected for this business but not found (CRM, ERP, data warehouse); say what to confirm. |

Include the source in the text. Note what the first pilot needs (usually none connected). If the seller's `never_recommend` list contains a system the client already uses, describe it neutrally as the client's system; never recommend it.

## Output checklist

Client facts with sources; 3 starting accounts or opportunities; 3 to 4 teams with a 6-step flow each; one worked example per team; the systems list; 3 to 6 decisions for day one; open questions you could not answer (put them in `ready.decisions` or the systems `not_established` rows, not in invented content).
