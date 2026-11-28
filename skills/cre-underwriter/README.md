# cre-underwriter

A Claude skill that underwrites multifamily apartment acquisitions from the buyer's seat. Give it an offering memorandum, a T-12, a rent roll and the sponsor's Excel model, and it tells you whether to buy, the most you should pay at your target return, how the debt sizes, and what the GP earns.

## What it does

- **Checks what you have first.** A found / missing table for the OM, T-12, rent roll, sponsor model and debt terms. Missing pieces become specific questions for the sponsor, never silent guesses.
- **Rebuilds the numbers.** A deterministic Python calculator (standard library only) for price and all-in basis, NOI bridge, cap rates, yield on cost, debt sizing and DSCR, levered and unlevered IRR, GP fees and promote, LP net returns, and the max bid that hits your target IRR.
- **Tests against the market.** Routes each deal to its own metro, builds a dated market file when there is none, and pulls live cap-rate surveys, sale comps and renovated rent comps when a web research tool is connected.
- **Runs three cases.** Sponsor case (untouched), rebased case and market-evidence case, plus sensitivities on exit cap, renovation premium, opex, timing and price.
- **Gives a verdict you can check.** GO, GO-AT-PRICE or PASS, with a max bid, a walk-away price, confidence labels and the input that flips it. Integrity checks (monotonicity, reconciliation, IRR bounds) run on every calculation.
- **Writes the memo.** A Word memo with charts in your branding, or a markdown memo, plus a short chat summary.
- **Also:** LP review of another sponsor's deal, a broker OM audit, off-market lead research from public records, and a frozen export of the numbers for an offering memorandum.

## Getting started

### Claude.ai

1. Download this folder as a ZIP file.
2. Go to Settings > Capabilities. Turn on code execution and file creation.
3. Go to Customize > Skills. Click +, choose Upload a skill, and pick the ZIP file.
4. Start a chat, attach a deal's files, and ask: "Underwrite this deal. What's our max bid?"

### Claude Code

Copy the `cre-underwriter` folder to `~/.claude/skills/`. Start Claude Code in the folder that holds your deal files and ask it to underwrite the deal. For the Word memo, install the two packages if they are missing: `python3 -m pip install python-docx matplotlib`.

### First run

The first time you use it, the skill sets up your profile. This happens once. It reads what you already attached and drafts what it can, then asks up to 5 questions, one at a time, each with a suggested answer you can accept with "yes":

1. **Who you are and your seat:** your firm name, whether you buy and operate (GP buyer) or invest as an LP, and who makes the go or no-go call.
2. **Your return hurdle:** the target levered IRR for the max bid. Suggested: 15%, with 20% also shown.
3. **Your markets and buy box:** upload your investment criteria or name your target metros, or let it route each deal by location.
4. **Your own files:** upload your underwriting model, a past memo, or a sample rent roll or T-12, so it follows your usual assumptions and layout. Or say "none for now".
5. **Output and branding:** a Word memo (suggested) or markdown, and optionally your logo, brand colors and firm name for the memo header.

It saves your answers to `cre-underwriter-profile.md`, reads them back in one line, and starts on your deal.

- In Claude Code it saves to `~/.config/cre-underwriter/cre-underwriter-profile.md`.
- In Claude.ai, files do not carry between chats, so it gives you the profile to download. Add it (and your logo or model, if any) to your Project files, or upload it with each deal.

After that, every deal goes straight to the underwriting. To change your answers, say "update my setup".

## Try it on the example

The folder includes a fully fictional deal, Juniper Flats (96 units, invented city, invented numbers), so you can see the output before using your own files:

```
python3 scripts/gp_underwrite.py assets/examples/juniper-flats-input.json
python3 scripts/gp_underwrite.py assets/examples/juniper-flats-market-input.json
python3 scripts/charts.py assets/examples/juniper-flats-charts.json --out-dir assets/examples/charts
python3 scripts/build_docx.py assets/examples/juniper-flats-memo.json --out "Juniper Flats GP Underwriting.docx"
python3 scripts/to_om_export.py assets/examples/juniper-flats-input.json --scenario "Sponsor case, 5-year hold" --out-dir frozen
```

Or in a chat: "Run the cre-underwriter example deal and show me the memo."

## What it asks before doing

It never sends, shares, uploads or contacts anyone on its own. It drafts killer questions and next steps for you to send, asks before spending research credits beyond a small per-deal budget, and asks before replacing an existing memo or export.

## Requirements

| Need | Required? |
|---|---|
| Claude with Skills and code execution | Required for the calculator, charts and Word memo; without code execution the memo arrives in chat |
| python-docx and matplotlib | For the Word memo and charts |
| A web research tool (Firecrawl, Exa or built-in web search) | Recommended for live comps, cap rates and rent law |

## Disclaimer

Output is analysis, not investment, legal, tax or lending advice. The verdict is a model result built on the documents you supply and the public evidence it finds; verify every figure before relying on it. The example deal and market file are fictional.

## License

MIT. See the LICENSE file in the repository root.

Shared free by MBC (mbc-partners.com). Want it set up and customized for your deals, markets and models? Book a 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
