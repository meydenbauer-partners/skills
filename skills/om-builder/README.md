# OM Builder

A Claude skill that builds, revises and checks real estate offering memorandums (OMs), Investment Overviews and teasers in your own brand, with every number traced to a source.

## What it does

- Builds an OM or Investment Overview from your underwriting: your own Excel model, T-12, rent roll, lender quote or an existing OM. It also reads the frozen export from the sister skill `cre-underwriter`, if you use it.
- Never invents a number. A figure no document holds prints as a highlighted placeholder like `[SPONSOR-DATA: debt.rate]`, and you get the list of questions for the sponsor.
- Catches conflicts: a cap rate that does not match NOI and price, two hold periods, a lease newer than the rent roll.
- Outputs HTML and PDF (default), PowerPoint with editable text, or Figma (with the Figma connector).
- Checks every page as an image: brand colors, contrast, footers, fonts, page count, selectable text, flattened pages.
- Runs sponsor comment rounds with a revision register, and packages a clean handoff folder.
- Asks before anything leaves your machine. It never sends, shares or publishes.

An OM is marketing material for a securities offering. Your counsel must review the disclaimers and offering language. This skill does not give legal advice and never writes legal text; it prints your counsel-approved text word for word, or a placeholder until you upload it.

## Getting started

### Claude.ai

1. Download this folder as a ZIP file.
2. Go to Settings > Capabilities. Turn on code execution and file creation.
3. Go to Customize > Skills. Click +, choose Upload a skill, and pick the ZIP file.
4. Start a chat, attach your model, T-12 or rent roll, and ask: "Build an OM for this deal."

### Claude Code

Copy the `om-builder` folder to `~/.claude/skills/`. Open Claude Code in your deal folder and ask: "Build an OM for this deal."

### First run

The first time you use it, it asks up to five questions, one at a time, each with a suggested answer you can accept with "yes":

1. Your sponsor name and website (it reads your colors and fonts from the site).
2. Upload your logo and, if you have one, a brand guide.
3. Upload your counsel-approved disclaimer and footer legend.
4. Your preferred output: HTML and PDF (recommended), PowerPoint, or Figma.
5. Upload your track record or sponsor bio.

It saves your answers to `om-builder-profile.md` (your uploads go in `om-builder-brand/` next to it), reads them back in one line, and gets to work. It does not ask again. Say "update my setup" to change an answer. In Claude.ai, download the profile file it gives you and attach it to later requests.

## How to supply your data

| You have | What happens |
|---|---|
| A frozen export from `cre-underwriter` | Used as is, after a hash and consistency check |
| Your own model, T-12, rent roll, lender quote | It builds the export itself, citing file and cell or page for every figure, and lists what it could not source |
| Only an existing OM | It carries those figures as secondary, flags each for confirmation against the model |
| Numbers typed in chat | It asks for the document that holds them |

The export format is in `references/underwriter-export-contract.md`.

## Try it on the fictional example

```
python3 scripts/om_export.py build assets/example-deal/figures.json --out-dir /tmp/larkspur/frozen
python3 scripts/build_html.py --content assets/example-deal/content.json \
  --results /tmp/larkspur/frozen/results.csv \
  --profile references/sponsors/example-sponsor.md --out /tmp/larkspur/build
python3 scripts/render.py --html /tmp/larkspur/build/om.html --out /tmp/larkspur/build
```

Larkspur Court and Fernhollow Example Partners are invented. The example has no disclaimer on file, so its legal page and footers show the counsel placeholder, as yours will until you upload counsel's text.

## Files

| Path | What it is |
|---|---|
| `SKILL.md` | The instructions Claude follows |
| `scripts/` | Export writer and checker, HTML, PDF and PowerPoint builders (Python 3) |
| `assets/template/om.css` | Page template; your colors and fonts fill it in |
| `assets/example-deal/` | Fictional figures, copy and logo |
| `references/` | Provenance rules, export contract, build pipeline, QA checks, comment rounds, sponsor profile template, acceptance tests |
| `evals/evals.json` | Test prompts with expected behavior |

## Requirements

Python 3. Chrome or Chromium for PDF output (otherwise print `om.html` to PDF from any browser). `python-pptx` for PowerPoint. The Figma connector for Figma output.

## License

MIT.

Shared free by MBC (mbc-partners.com). Want it set up and customized for your brand, deals and templates? Book a 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
