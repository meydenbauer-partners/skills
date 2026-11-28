# Provenance, conflicts and financial lineage

## Evidence labels

| Label | Meaning |
|---|---|
| VERIFIED | Directly supported by a reliable source that was opened |
| APPROVED | Explicitly accepted by the sponsor or the user, with a record |
| IMPLEMENTED | Confirmed in the latest exported file |
| PENDING | Requested or drafted, not confirmed in the export |
| INFERRED | Derived from evidence, not stated. Never printed |
| UNVERIFIED | Evidence insufficient. Never printed; asked of the sponsor |
| CONFLICTED | Sources disagree. Both values and sources listed |
| SPONSOR-DATA | Needed and not in the frozen export. Asked, never invented |

## Source discovery

Before any design or copy work:

1. Search every name of the asset in every place the user gave access to (uploaded files, the deal folder, connected drives, email or chat connectors, repos, design files). Include the marketing name, the legal or seller name, the street address, the sponsor name, the broker name and prior working titles. Log the search terms.
2. Log which account or folder each search ran in. Use exact-phrase queries. Stay inside this deal: do not open other deals' or other clients' material that turns up in a search.
3. Build an inventory table: artifact, location, what it holds, read method (full text, snippet only, visual, metadata only, not accessible), checked against an original or not.
4. Never claim to have inspected a document, account or file you did not open. If a source is named but not reachable, record its known identifier and the access limit.
5. Classify each source: seller or broker package, sponsor model, operating statement, rent roll, lender quote, third-party data, meeting note, chat history, AI draft, prior OM. Chat history and AI drafts are never evidence for a figure. A prior OM is secondary evidence only.
6. Every figure placed on a page carries a figure id that resolves to a document and a location (page, tab, cell or timestamp). A figure with no source is not placed. It goes on the issue log as UNVERIFIED and to the sponsor as a question. A blanket footer such as "reproduced from the seller's package" is not a source for any single figure.
7. Write "not found in accessible extracts" unless the original was read in full. Only then may you write "confirmed absent".
8. Keep the source codes and page references printed in seller material.

## Source of truth and conflict resolution

Track three states separately. A change can be approved and not implemented, or implemented and not approved.

- Decision state: requested, approved, superseded.
- Build state: pending, implemented.
- Evidence state: verified, inferred, unverified, conflicted.

Rules:

1. Prefer the latest explicit, applicable, approved instruction. Confirm it against the latest artifact before acting.
2. A newer instruction about one page does not authorize changes to other pages.
3. Earlier instructions that still apply stay in force.
4. A draft, screenshot or task-list line is not proof of implementation. Open the current artifact.
5. Never reconcile conflicting financial figures silently. Record both values, both sources, the page impact and who must answer.
6. Keep exact values, units, dates and the calculation basis.
7. Frozen export figures win over any number typed in chat, copy or an image.
8. A superseded figure stays in the register as history and never appears on a page as current. A historical lease figure is superseded by a signed lease only when the signed lease, or a rent roll dated on or after its signing, is on file.
9. A fact dated after the latest rent roll cannot be verified against that rent roll. Mark it CONFLICTED until a newer source is on file.
10. State the renovation status (renovated, unrenovated, as delivered) and the signing date beside every lease or rent figure. Never carry a renovated label onto an unrenovated lease, or the reverse.
11. Do not change an approved design system, disclosure text or fee wording unless the instruction names it.

## Financial data lineage

1. Read figures only from the frozen export (results file plus hashes). If none exists, build one from the user's documents with `references/building-the-export.md`, or stop the build and ask. A QA-only or review run may continue against the model print; it labels every figure check PROVISIONAL (model print, not frozen export) and says so in the report.
2. Each figure has an id, value, unit, period, basis (actual, trailing, pro forma, projected), source document and cell or page. Pages reference the id, never a typed number.
3. Re-derive every ratio before placing it: cap rates, per-unit and per-SF values, percentages, averages, sums (`om_export.py check` does the common ones). A difference above rounding (more than half of the last printed digit) is a CONFLICT. Report it; do not fix it.
4. A ratio the export does not hold is not printed, even when it can be derived. Show the derived value as a check with its formula, and ask whether to add it to the export (and on which basis).
5. State the denominator of every per-unit figure (for example, units including commercial).
6. Label assumptions as projected and actuals with their period. Name each trailing period when a page mixes them.
7. Do not show metrics the sponsor profile retires unless the sponsor waives the rule in writing.
8. Copy fee tables, preferred return and promote tiers from the model and the sponsor's confirmation. Never reuse tiers from an example OM or another deal.
9. Sub-totals must tie to the model. Report any unattributed difference, such as unit-level renovation scopes that sum to less than the stated budget.
10. Keep third-party market statistics with source, date and a saved copy of the source document.
11. Hold one scenario across every page. Two hold periods or two models in the inputs is a hard stop only when the brief does not name the governing one, or when pages would mix figures from different scenarios.
12. Rounding is display only and follows the profile. A rounded rate, fee or split that changes the stated value (6.25% shown as 6.3%) is a QA finding until the sponsor's rule covers it.
