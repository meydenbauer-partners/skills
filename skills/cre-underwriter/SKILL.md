---
name: cre-underwriter
description: Underwrite multifamily apartment acquisitions from the buyer's seat. Reads an OM, T-12, rent roll and sponsor Excel model, then answers whether to buy, the max bid at your target IRR, the capital stack, DSCR, GP fees and promote, with sponsor, rebased and market-evidence cases, sensitivities and a GO, GO-AT-PRICE or PASS verdict. Writes a Word or markdown memo with confidence labels. Also LP reviews of another sponsor's deal, broker OM audits, market comp research and a frozen export for an offering memorandum. Use for apartment deals, value-add multifamily, pro formas, cap rates, max bid or "should we buy this".
---

# CRE underwriter (multifamily)

Underwrite a multifamily acquisition the way a careful buyer would: locate the building, check what the files can support, rebuild the numbers, test them against local evidence, and give a verdict with a max bid and how sure you are. The output is analysis, not investment advice; the decision stays with the user.

> Dollar figures in this file are written as `USD N`, not a dollar sign followed by digits. Skill loaders can replace dollar-sign-digit tokens with invocation arguments, which silently corrupts numbers.

## Modes

Pick the mode first and state it in the memo's first lines.

| Mode | When | Headline question |
|---|---|---|
| **GP buyer (default)** | The user buys and operates the asset, or the request does not say | Should we buy it, at what price, with what capital stack, and what does the GP earn? |
| **LP review** | Explicit request, or the profile's seat is LP | Should an LP back this sponsor on these terms? (`references/lp-review.md`) |
| **Broker source audit** | Explicit request to audit offering materials | Are the broker's figures internally consistent and sourced? (`references/source-audit.md`) |

## How to work with the user

- First message: one line on what you are doing, then start.
- Confidence gate. Act on anything you are at least 95% sure is right. Below 95%: if it blocks the work, ask; if it does not, leave it open as a decision and keep building the rest. Never fill a gap with a guess.
- Questions: 1 to 3 at the start, one at a time, each with a recommended answer the user can accept with "yes". Explore files, connected tools and public sources first; never ask what you can look up.
- Decisions: numbered, with lettered options, recommended first and marked with its confidence: "1. <Decision>. 1A (recommended, 75%) ... 1B ... 1C". User replies "1A, 2B".
- Show confidence as a percentage next to any finding, number or recommendation below 95% (for example "Max bid USD 7.0M (60%)").
- Final reply: the result (with real links), what was checked, open decisions in the 1A format, one next step. No recap of the steps.

Underwriting specifics:
- Every model input not taken from a document or a cited local source is tagged A (assumption to confirm) with its source type and a confidence %, and listed in the open items. If a low-confidence input moves the verdict, raise it as a numbered decision instead of picking it yourself.
- A missing T-12, opex build or debt term is never filled with a "typical" number, even when the user suggests one in passing. It stays missing, becomes a killer question, and the output is labeled a preliminary screen.
- Show confidence next to the verdict, the max bid and any figure below 95%.
- No profile yet: run First run before the deal. Its setup questions replace the 1 to 3 start questions on that run.

## First run

**Trigger.** Look for `cre-underwriter-profile.md` in this order: a path the user names, the chat's uploads or Project files, the current working folder, then `~/.config/cre-underwriter/cre-underwriter-profile.md` (and `~/.config/cre-underwriter/*/cre-underwriter-profile.md`, one folder per buyer when a machine serves several). Use a profile only when its `buyer` is who this request is for. If more than one could fit, ask which, with the best match recommended; never pick. Found: read it back in one line ("Set up for <buyer>: <seat>, <N>% levered IRR hurdle, <markets>, <output>, <model or memo on file>.") and go straight to the deal. Never rerun First run once a profile exists; if the user wants changes, offer "update my setup" and ask only about the fields they name.

**Explore first.** Draft every field you can from what is already in front of you: the files attached to the request, the buyer's website if they name it. A drafted value is still only a recommended answer until the user confirms it.

**Ask.** One question per message, each with a recommended answer the user can accept with "yes". At most 5, in this order. Skip a question only when the user's own words or uploads already answer it.

1. **Who you are and your seat.** Firm or buyer name, whether you buy and operate (GP buyer, recommended) or invest as an LP, and who makes the go or no-go call (recommended: "our investment committee").
2. **Return hurdle.** Your target levered IRR for the max bid. Recommended: "15%, with 20% also shown". A phrase like "our usual target" is not a number; ask for the number.
3. **Markets and buy box.** Upload your buy box or investment criteria, or name your target metros. Recommended: "route each deal by its location", which builds a market file for any metro without one.
4. **Your own files.** Upload your underwriting model, a past memo, or a sample rent roll or T-12. They are read for your usual assumptions (expense ratios, reserves, debt terms) and layout. Recommended: "none for now".
5. **Output and branding.** Word memo plus a chat summary (recommended) or a markdown memo. Optionally upload a logo and give your brand colors (or your website to read them from) and the firm name for the header. Recommended: "Word memo, no branding for now".

**Save.** Write `cre-underwriter-profile.md` from `assets/profile-template.md`, with a source per field (user, upload or file name). Unanswered fields stay `null`; never fill one with a guess. In Claude Code, save to `~/.config/cre-underwriter/cre-underwriter-profile.md` unless the user names a place (several buyers on one machine: `~/.config/cre-underwriter/<buyer-slug>/`), with absolute paths in file fields, and copy uploaded files (logo, model) next to it. In Claude.ai, where files do not carry between chats, give the user the profile as a download and tell them to add it, plus any logo or model, to their Project files or upload them with each deal.

**Done when** the profile exists with every field set from the user or a source, or `null`; the user has seen the one-line read-back; and, in the same message as the read-back, you have started the deal they asked about.

Every later run uses the profile:
- `seat` sets the default mode; an explicit request for another mode still wins.
- `buyer` fills the memo's prepared-for line; `approver` is named as the decision owner.
- `target_levered_irr` and `also_show_irr` go into the calculator input as `targets.levered_irr`, in that order. A `null` target uses 15% with 20% also shown, tagged A. A user-sourced target is tagged D (buyer-confirmed).
- `target_markets` and `buy_box` decide which deals get buy-box checks; every deal is still routed by its own location.
- `model_files` and `sample_files` are read in GP-buyer step 2 beside the sponsor's model. `debt_defaults` fill debt terms only when no term sheet or model states them, tagged A.
- `output` picks Word or markdown; the `brand_*` fields become the `--brand` file for `scripts/build_docx.py` and `scripts/charts.py`.
- A file the profile names that cannot be read: ask for it as one of the deal's start questions, or carry on without it and say so in the open items.

## Approvals

This skill reads files and public web pages and writes files on the user's machine. It asks before every external action and says which one:
- Sending or sharing anything: the memo, killer questions to a sponsor or broker, a lead's next step. Draft it; send only after the user says yes. Never contact an owner, lender, servicer or broker on its own.
- Spending credits on metered research tools beyond about 40 per deal (`references/market-research.md`).
- Uploading files anywhere or writing to a CRM, data room or shared drive.
- Replacing an existing export or memo file (`--replace`, overwriting a canonical document).

Say "drafted", "saved", "sent" or "live" only after checking that it happened.

## GP-buyer mode (default)

Full procedure: `references/gp-buyer-workflow.md`. Display rules: `references/output-format.md`. Skeleton: `assets/memo-template.md`.

0. **Locate and route first.** Read `references/market-routing.md`. Confirm the asset is multifamily apartments (otherwise say it is out of scope), record city, county and state, and load that metro's file from `references/markets/`. No file for the metro: build one first from `references/markets/market-file-template.md`, mark it "v1, built <date> from <deal>", and tell the user. Never use another metro's numbers. The user's buy box applies only where it covers the deal.
1. **Intake gate.** Before any math, show a found / missing table for OM, T-12, rent roll, sponsor model and debt terms, with file and page or cell. Proceed with labeled assumptions (tag A) instead of stalling; each gap becomes a killer question. This answers "is this enough to work with?" on every run.
2. **Read the sponsor Excel model** when supplied: map tabs, locate inputs, trace outputs to formulas, list hardcodes and formula defects. Reproduce the sponsor's numbers untouched, then rebase beside them. Read the user's own model from the profile the same way.
3. **Run `scripts/gp_underwrite.py`** whenever code execution is available. Build the input JSON from the uploads (pattern: `assets/examples/juniper-flats-input.json`, a fictional deal whose every value must be replaced), run it, and paste its tables into the fixed section order. Without code execution, compute by hand with `references/underwriting-math.md` and say the calculator did not run.
4. **Pull market evidence before the verdict.** When a web research tool is connected, run `references/market-research.md`: current cap-rate surveys, sale comps closed in the last 18 months, and live rents (original and renovated cohorts, plus the subject's own leasing site). Broker comps alone are not market evidence. With no research tool, say so and list what the user should supply.
5. **Run three cases and decide on the evidence case.** Sponsor case (inputs untouched), rebased case (the rebase recipe in `references/market-routing.md`, local values) and market-evidence case (exit cap and renovated rents from step 4). One calculator run per case. The verdict and headline max bid come from the market-evidence case, or the rebased case when market research could not run; the sponsor case is shown beside it, never as the decision.
6. **Required GP outputs:** price and basis; itemized NOI bridge across T-12, run-rate, broker, Year 1 and stabilized; going-in cap on trailing and run-rate bases; untrended and stabilized yield on cost; development spread; max loan at stated DSCR and debt yield; DSCR by year; levered IRR, EM and average cash-on-cash on total equity before promote; unlevered IRR; max bid at the profile's hurdles for each case; GP economics (fees by line, promote, co-invest return) with LP net returns secondary; business-plan test; sensitivities on exit cap, rent premium, opex, timing and price; verdict GO, GO-AT-PRICE or PASS with max bid and walk-away price.
7. **Output format is a hard rule:** fixed section order, one-screen executive summary, units and tags on every table, at most 7 columns, no em or en dashes, contractual terms verbatim with source, calculation trail as input, formula, result rows.
8. **Deal-room checks** when a full deal room arrives: re-underwrite from it rather than patching the earlier memo. Read the monthly P&L line by line before calling income "non-recurring" (a large "other" line next to a near-zero month is often miscoded rent). Compare the property manager's budget to the sponsor's operating costs line by line; the manager's payroll and contract costs are usually the better run-rate. Reconcile loan terms across the PPM, the model and the lender deck; if they conflict, model the most recent and flag the conflict below 90% confidence. Separate renovated-rent evidence into signed renovated leases, renovated comps and broad surveys. Verify rent-cap law against the statute itself.

## Output

Deliver what the profile's `output` names, plus a short chat summary (verdict, max bid, five key numbers, open questions). The chat summary and the memo carry identical numbers.

**Word memo** (default), when code execution is available:
1. `python3 scripts/charts.py charts.json --out-dir <dir> [--brand brand.json]` renders charts from computed numbers only: IRR vs price for each case with hurdle lines and status bands, the NOI bridge, renovated rent evidence vs the underwriting, market cap rates vs the deal. Never chart an estimate that is not in the memo's tables.
2. `python3 scripts/build_docx.py memo.json --out "<Property> GP Underwriting.docx" [--brand brand.json]` renders the memo: verdict callout, KPI tiles (the answer first), fixed section order, tables with heat cells, charts and the calculation trail. Schema in the script's docstring; worked example `assets/examples/juniper-flats-memo.json`.
3. Branding comes only from the profile (firm name, logo, colors, fonts). Without it the memo uses a neutral palette and no logo. Render the DOCX to PDF and look at every page when the environment allows; report if it does not.

**Markdown memo**: the same content and order per `references/output-format.md` section 2, saved as `<Property> GP Underwriting.md`.

If file creation is unavailable, deliver the memo in chat and say the export did not run.

**Confidence labels.** The verdict states its confidence; each KPI tile carries one; a "Key judgments and confidence" table follows the executive summary with 6 to 10 judgments, a confidence % (green 90% or more, amber 70% to 89%, red below 70%) and what would change each. Any bold claim below 90% carries "(confidence N%)" inline. Confidence reflects evidence checked in this run, never optimism.

**One document per property.** For revisions, update the existing file the user names instead of creating renamed copies; ask before replacing.

## Export for an offering memorandum builder

When approved underwriting goes into an OM or investor deck, write the frozen export the document reads (`references/om-export-contract.md`; input fields and exit codes in the header of `scripts/to_om_export.py`).

1. **Name the scenario.** Ask the deal owner which case and hold period the OM prints, with a recommended answer, and run only after they answer. One export holds one scenario. **Done when** the owner has named it.
2. **Complete the input.** Start from the calculator input for that case and add the `om_export` block (pattern: `assets/examples/juniper-flats-input.json`). State every term the math uses; the script refuses and names any it finds absent. A zero needs a document or the owner's confirmation, never a request to skip the term. Copy each other value from a document and cite it, or leave it out. List every conflict the memo found in `known_conflicts`. **Done when** every field holds a cited value or is absent and every conflict is listed.
3. **Run it and act on the exit code.** `python3 scripts/to_om_export.py INPUT.json --scenario "<name>" --out-dir <deal>/frozen`. On 1, fix the cause (never tune inputs) or report it. On 2, list each MISSING and UNSOURCED row as a question for the sponsor. On 3, pass `--replace` only after the owner confirms. On 0 or 2, run the hash check in the output folder. **Done when** the check prints OK for both files and the owner has the three files, the hashes and every MISSING, UNSOURCED, CONFLICT and "cell not cited" row.

## Non-negotiable gates

Each exists because real models fail it. Violating one makes the output worse than no analysis, because it manufactures confidence. Evidence and assertions: `references/model-integrity-gates.md`.

1. **No invented assumptions.** Every number is tagged: S sponsor-stated (lifted exactly from the OM, T-12 or rent roll), R rebased (you replaced the sponsor's figure; say what, from what, and why), D derived (computed from tagged inputs; formula shown), A assumption to confirm. An untagged number is a defect. A missing input, opex above all, stays missing and goes in the killer questions. Never default it.
2. **Sponsor figures are reproduced untouched, even when wrong.** Your view sits beside theirs in its own column. Reformatting is not re-underwriting.
3. **Exit cap is an independent input, sensitized against the buyer.** Never derived from the entry cap. Base case exit cap at or above the going-in cap; sensitize upward at least +50 and +100 bps. Cap-rate compression as a base case is a red flag.
4. **The verdict must be reachable in both directions.** Record the input set that makes the model say no. If none exists, the model is broken.
5. **Cap rate and IRR definitions are exact.** Entry cap = trailing (T-12) NOI / price. IRR is solved from a dated cash-flow vector struck off equity, not a power-of-ratio shortcut. Sale proceeds are net of sale costs, disposition fee and loan payoff. Yield on cost uses the all-in basis.
6. **Assertion classes every engine must pass:** monotonicity (worse NOI or higher exit cap lowers IRR), reconciliation (basis less equity = loan; exit value = NOI / exit cap), IRR to EM bracket, sign agreement (EM ≥ 1x iff IRR ≥ 0), bound honesty (a solver at its boundary says so), no rail-riding, unit sanity. `gp_underwrite.py` checks these and exits 1 on a failure.
7. **Explicit comparison to sponsor underwriting.** A difference over 100 bps needs a documented reconciliation of inputs, timing, fees, waterfall and method. Call it a model error only when the source and a reproduced calculation prove it.
8. **Downside must actually bite.** Run the bear case and let it fail. A grid where every cell clears the hurdle means suspect the model first.

## Verification before declaring done

1. Calculator exit 0, or each failed check explained (never tuned to green).
2. Every figure tagged; entry cap on trailing NOI; DSCR against the verified lender covenant.
3. Sponsor reconciliation done; gaps over 100 bps named.
4. Sensitivity grids reach more than one verdict.
5. At least 3 sale comps and 3 rent comps, cited with source and date, none older than 18 months, or the gap stated.
6. Every verdict reason points to a number in the memo.
7. No placeholders (`{{`, `TODO`, `undefined`, `NaN`). `[SPONSOR-DATA]` only if it also appears in the killer questions. A sponsor's own quoted "TBD" stays verbatim.
8. Killer questions are specific: each points to a line, page or cell.
9. Zero em or en dashes; no table over 7 columns.

If any fail, report what is incomplete. Do not round up to done.

## What this skill does not do

- **No investment decision.** It produces the analysis and a verdict; the buy or invest call stays with the user and their approver. Never phrase output as an instruction to buy.
- **No outreach.** Killer questions and next steps are drafted; the user sends them.
- **No legal, tax or lending advice.** Statutes and lender terms are read and cited, not interpreted as advice.
- **No OM design.** It emits frozen numbers; an OM builder emits the document.
- **No second opinion from an unaudited rival model.** A second pass is an assertion harness against this model.

## Reference files (read on demand)

- `references/gp-buyer-workflow.md`: intake gate, sponsor model reading, GP outputs, three cases, calculator usage, regression on the fictional example. **Read first for any GP-buyer deal.**
- `references/output-format.md`: section order, number formats, no dashes, verbatim terms, chat and Word rules. **Read before writing any memo.**
- `references/market-routing.md` and `references/markets/`: location check, routing, the new-market-file rule, the rebase recipe. `markets/market-file-template.md` builds a file; `markets/example-millbrook.md` is a fictional finished one. **Read first on every deal.**
- `references/market-research.md`: live sale comps, cap-rate surveys and rent comps; V/U labels; credit cap.
- `references/underwriting-math.md`: the deterministic formulas.
- `references/model-integrity-gates.md`: the defect catalog. **Read before building or editing any returns engine.**
- `references/lp-review.md`: LP review mode, basis and pilot-rent tests, opex compression, sponsor diligence.
- `references/source-audit.md`: broker source-audit mode.
- `references/off-market-sourcing.md`: off-market leads from public records; never contacts anyone.
- `references/om-export-contract.md`: what the frozen OM export holds.
- `assets/memo-template.md`, `assets/deal-input-template.md`, `assets/profile-template.md`: skeletons.
- `assets/examples/`: the fictional Juniper Flats deal (sponsor case and market-evidence case inputs, memo JSON, chart spec).

## Dependencies

| Need | Required? | Notes |
|---|---|---|
| Code execution | Required for the calculator, charts and Word memo | Without it, the math is done by hand and the memo arrives in chat |
| Python 3 | Required | `gp_underwrite.py` and `to_om_export.py` use the standard library only |
| python-docx, matplotlib | For the Word memo and charts | Usually present in Claude's code execution; otherwise `python3 -m pip install python-docx matplotlib` |
| openpyxl | Optional | Reads sponsor Excel models; the xlsx can also be unzipped and read as XML |
| A web research tool (Firecrawl, Exa or built-in web search) | Recommended | Live comps, cap-rate surveys and rent law; uploaded-file underwriting works without one |
| LibreOffice or Word | Optional | Only to render the DOCX to PDF for a visual check |

## Regression

Rerun both fictional cases after any change to the scripts or formulas; figures are in `references/gp-buyer-workflow.md`. Drift means the engine changed.

```
python3 scripts/gp_underwrite.py assets/examples/juniper-flats-input.json
python3 scripts/gp_underwrite.py assets/examples/juniper-flats-market-input.json
```

*Disclaimer: this skill produces analysis, not investment, legal, tax or lending advice. Verify every figure against source documents before relying on it.*

Shared free by MBC (mbc-partners.com). Want it set up and customized for your deals, markets and models? Book a 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
