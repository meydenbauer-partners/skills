# GP-buyer memo template

Fill-in skeleton for the GP-buyer memo (markdown, or the content plan for the Word memo). Rules: `references/output-format.md`. Replace every `{{...}}`; leave no braces in the final memo. No em or en dashes. Tables at most 7 columns. Tags: S sponsor-stated, R rebased by you, D derived, A assumption to confirm. When `scripts/gp_underwrite.py` ran, paste its tables into the matching sections instead of retyping.

---

# {{PROPERTY}}: GP acquisition underwriting

Market: {{CITY}}, {{COUNTY}}, {{STATE}} ({{core market / outside core}})

{{ADDRESS}} | {{UNITS}} units | built {{YEAR}} | prepared {{DATE}} for {{BUYER}} | mode: GP buyer | decision owner: {{APPROVER or not set}}

## 0. Intake gate

| Input | Found | File and location | Note |
|---|---|---|---|
| Offering memorandum | {{yes/no}} | {{file, pages}} | |
| T-12 | {{yes/no}} | {{file, sheet}} | {{period}} |
| Rent roll | {{yes/no}} | {{file, date}} | |
| Sponsor model | {{yes/no}} | {{file, tabs}} | |
| Debt terms | {{yes/no}} | {{source}} | |

Scope: {{full GP underwriting or preliminary screen, and why}}. Assumptions adopted to proceed: {{list, each tagged A}}.

## 1. Executive summary

**Verdict: {{GO / GO-AT-PRICE / PASS}}. Recommended max bid USD {{MAX_BID}} ({{TARGET}} levered IRR target, {{confirmed in your profile / to confirm}}). Walk away above USD {{WALK_AWAY}}.**

| Key number | Value | Tag |
|---|---|---|
| Proposed price | {{}} | S |
| Max bid at target | {{}} | D |
| Levered IRR, total equity, pre-promote | {{}} | D |
| Year 1 DSCR | {{}} | D |
| Development spread | {{}} | D |

- {{Reason 1, with number and section}}
- {{Reason 2}}
- {{Reason 3, including the input set that flips the verdict}}


## 1b. Key judgments and confidence

| Judgment | Confidence | What would change it |
|---|---|---|
| [Verdict] | [N%] | [Evidence that would flip it] |

## 2. Price and basis

{{Calculator "Price and basis" and "All-in build" tables}}

## 3. NOI bridge

{{NOI bases and going-in yields table}}

{{Bridge T-12 to Year 1; bridge Year 1 to stabilized}}

Note: {{one line on which NOI the price is really paying for}}.

## 4. Yield and spread

| Metric | Value | Calculation | Tag |
|---|---|---|---|
| Untrended yield on cost | {{}} | Year 1 NOI {{}} / all-in {{}} | D |
| Stabilized yield on cost | {{}} | Year {{N}} NOI {{}} / all-in {{}} | D |
| Exit cap | {{}} | input | {{S/R}} |
| Development spread | {{}} | stabilized YoC less exit cap | D |

## 5. Debt and coverage

{{Debt sizing table; annual cash flow table with DSCR by year}}

## 6. Project returns (total equity, before promote)

{{Project returns table}}

## 7. Max bid

{{Max bid table}}

## 8. GP economics and LP net returns

{{GP economics table, then class returns table and sale waterfall}}

Terms as written: {{verbatim pref, splits, fees, with source cell or page}}.

## 9. Business-plan test

{{Business-plan table}} Rent comp support: {{renovated rent vs renovated cohort effective rents, section 10}}.

## 10. Market evidence

{{Sale comps, cap-rate surveys and rent comps per references/market-research.md; each comp V or U with URL and retrieval date}}

Note: this memo is analysis, not investment advice.

## 11. Sensitivities

{{Sensitivity A, B and C tables}}

## 12. Sponsor model review

{{Sponsor reconciliation table}}

| Finding | Cell or page | Effect | Classification |
|---|---|---|---|
| {{}} | {{}} | {{}} | {{confirmed defect / assumption difference / missing evidence}} |

## 13. Killer questions and open items

1. {{Question tied to a cell, page or missing input}}
2. {{}}
3. {{}}

## 14. Calculation trail and sources

| Result | Inputs | Formula | Value |
|---|---|---|---|
| Entry cap (trailing) | T-12 NOI {{}}, price {{}} | NOI / price | {{}} |
| Exit value | Year {{N}} NOI {{}}, exit cap {{}} | NOI / cap | {{}} |
| Equity | all-in {{}}, loan {{}} | all-in less loan | {{}} |

Sources: {{file names with pages or cells; URLs with retrieval dates}}.
