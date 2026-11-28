---
name: om-builder
description: Builds, revises and QAs real estate offering memorandums (OMs), Investment Overviews, teasers and four or six-pagers for any sponsor, syndicator or analyst, in the sponsor's own brand, from a frozen underwriting export or from the user's own model, T-12, rent roll or existing OM. Every figure traces to a source; missing or conflicting numbers become flagged questions, never guesses. Outputs editable HTML and PDF, PowerPoint or Figma, with visual QA, sponsor comment rounds and a handoff package. Use whenever someone asks to make, update, check or proof an OM, offering memo, investment overview, investor deck for a property deal, or to apply sponsor comments to one, even if they only say "turn this model into a deck for investors". Pairs with cre-underwriter, which produces the numbers, but works without it.
---

# OM Builder

The presentation layer for real estate offering documents. The numbers come from a frozen export (from `cre-underwriter`, or built here from the user's own documents); this skill owns the document and never computes a figure for print.

> Dollar figures in this skill are written `USD N`. The skill loader replaces a dollar sign followed by digits with invocation arguments.

An OM is marketing material for a securities offering. The legal page, footer legend and any offering language come only from text the user's counsel approved. This skill does not give legal advice and never writes or edits legal text.

## How to work with the user
- First message: one line on what you are doing, then start.
- Confidence gate. Act on anything you are at least 95% sure is right.
  Below 95%: if it blocks the work, ask; if it does not, leave it open as a
  decision and keep building the rest. Never fill a gap with a guess.
- Questions: 1 to 3 at the start, one at a time, each with a recommended
  answer the user can accept with "yes". Explore files, connected tools and
  public sources first; never ask what you can look up.
- Decisions: numbered, with lettered options, recommended first and marked
  with its confidence: "1. <Decision>. 1A (recommended, 75%) ... 1B ... 1C".
  User replies "1A, 2B".
- Show confidence as a percentage next to any finding, number or
  recommendation below 95% (for example "Latest approved: v7 PDF (70%)").
- Final reply: the result (with real links), what was checked, open
  decisions in the 1A format, one next step. No recap of the steps.

## First run

Look for the sponsor profile first: `om-builder-profile.md` (or `om-builder-profile-<sponsor>.md`) in the working folder, its parent, or the files the user attached. Several profiles and none named: ask which sponsor. Found: read it back in one line ("Using <sponsor>, <primary hex> and <accent hex>, <format> output, disclaimer <on file | missing>") and go to the Process. Never rerun the First run once a profile exists; offer "update my setup", which re-asks only the question the user names and saves the answer.

Missing: run this one-time interview before the task. One question per message, each with a recommended answer the user can accept with "yes". Ask for uploads instead of typing. Skip any question the user's files or website already answer with high confidence. These 3 to 5 questions replace the usual start questions.

1. **Sponsor name and website.** Recommend the name and domain from their email, files or prior OM. With a website, read its colors and fonts yourself (fetch the page, take the dominant brand colors and the font stacks) and draft them for question 2.
2. **Logo and brand colors.** "Upload your logo (PNG preferred; SVG works for PDF only) and, if you have one, a brand guide." Recommend the colors read from the website or a prior OM; with nothing found, recommend a neutral navy and gold set and say it is a placeholder.
3. **Disclaimer text.** "Upload your counsel-approved disclaimer and footer legend." Recommend uploading it now; until it is on file, the legal page and every footer print a COUNSEL TEXT placeholder and the document stays a draft. Never offer to write it. Ask who reviewed it and when, and record the answer as given.
4. **Preferred output format.** A, HTML and PDF (recommended: figures stay bound to the data); B, PowerPoint with native text; C, Figma (needs the Figma connector; check it with one read before recommending).
5. **Track record.** "Upload your track record or sponsor bio (past deals, metrics, team)." Recommend uploading it; without it the sponsor page stays a draft. Copy it 1:1 later; never write claims.

Save the answers with `references/sponsors/sponsor-profile-template.md` as `om-builder-profile.md` in the working folder; put uploads in `om-builder-brand/` next to it and reference them by relative path. In Claude.ai, give the user the profile as a download and ask them to attach it to later requests. Read it back in one line, then do the task they asked for. **Done when** the profile has a sponsor name, an output format, colors (from the user, the website, or an accepted placeholder) and an explicit answer for the logo, disclaimer and track record (a file or "not yet"), and the user has seen the read-back.

## Approvals

This skill drafts and saves locally. It never sends, emails, shares, uploads, publishes or deploys an OM, and it never contacts investors, sponsors or brokers. Ask first, naming the action and the target, before any of these:
- Sending or sharing a file, or posting it anywhere.
- Writing to a shared store (a shared drive, a shared Figma file, a CRM, a shared repo). Local files and the deal's own working folder are fine.
- Any credit spend, such as generating imagery in a paid tool or paid data lookups.

Report "drafted", "saved", "sent" or "live" only after checking. Questions for the sponsor go in the decision list for the user to raise.

## Hard stops

Stop and ask, in the 1A decision format, when any of these is true. Never pick a winner to keep moving. A stop that blocks only some pages becomes an open decision for those pages; keep building the rest.

1. A figure is not in the frozen export (mark it SPONSOR-DATA, print a bracketed placeholder, add it to the issue log). This holds even when the figure can be derived from other figures: show the derived value as a check and ask before adding it to the export.
2. Two sources disagree on a figure, a term or an instruction.
3. The latest approved version of the requested deliverable line cannot be named with evidence, and the user has not confirmed a first draft on that line.
4. Two models or scenarios are present (for example a 3-year and a 5-year hold) and the brief does not say which governs.
5. The request touches an approved page, disclosure, fee wording or design token it does not name.
6. The request is ambiguous ("delete this"): list the elements visible on the page and ask which one.
7. Counsel-owned text (disclaimers, offering legends, private placement language, anything about exemptions or accreditation) would need new wording. Use a bracketed placeholder; this skill never writes legal text.

## Process

Run every stage in order. A stage is done only when its completion criterion holds. A QA-only, review or version-lookup run skips stage 6 and edits no file; it reports findings against the files it was given.

### 1. Scope and access
Identify the sponsor, the deal and the deliverable (full OM, Investment Overview, single-page revision, QA only, handoff). Read the sponsor profile and any deal notes (`HANDOFF.md`, a README in the deal folder). Confirm each tool and store with one trivial read (uploaded files, connected drive, repo, Figma, PowerPoint, PDF render with `scripts/render.py`). Keep this deal's facts apart from every other deal.
**Done when:** a short access table lists each store and tool as reachable or not. With no files at all, the run is limited to replacement copy and a question list, and the report says so.

### 2. Source inventory
Search every name of the asset and build the inventory. Rules: `references/provenance-and-conflicts.md` § Source discovery.
**Done when:** the search terms are logged and every source has a class, a read method (full, snippet, visual, metadata only, not accessible) and a status (current, superseded).

### 3. Latest approved version
Order the versions of each deliverable line (the lines the profile names) separately, by date and approval record. **Approval** is a dated statement by the sponsor or the user (email, meeting note naming the speaker, or a comment that approves a named version) that names the file. A filename such as FINAL, the newest modified date, or a file sent to the sponsor is not approval. Open the governing one before any edit. When the requested line has no earlier version, ask the user to confirm it is a first draft. Record the answer; build only after it.
**Done when:** one version is named with its evidence (approval note, hash or date), or the user has confirmed a first draft, or hard stop 3 fires.

### 4. Freeze and reconcile the data
With an export: run `python3 scripts/om_export.py check data/frozen` (hashes, flags, ratio cross-checks); compare the hashes with the ones in the deal's handoff, or record them as the baseline on a first draft. With no export: build one from the user's documents with `references/building-the-export.md`, and tell the user what could not be sourced. Log or stop on each MISSING, CONFLICT, UNSOURCED, "cell not cited", DERIVED and SECONDARY row as `references/underwriter-export-contract.md` § Rules says. Ask the rounding rule now if the profile does not set it (recommended: one decimal on percentages). Reconcile every printed figure against the export.
**Done when:** the hashes check OK and match the handoff or are recorded as the baseline (a PROVISIONAL review run with no export skips this), every flagged row is on the issue log, and every figure on every in-scope page has a figure id or sits on the issue log as UNVERIFIED, SPONSOR-DATA or CONFLICTED.

### 5. Revision register
Log every comment before any edit: PDF comments, email, meeting notes, chat, and Figma version history and comments. Rules: `references/comment-rounds-and-handoff.md`.
**Done when:** every comment has a register row with decision state and build state set separately.

### 6. Build or revise
Edit the editable source only (export, `content.json`, template or Figma frame), then run the full build in order: `references/production-pipeline.md` § Build order. A new deal starts from `assets/example-deal/content.json`: replace all of its copy, keep figures as tokens. Design rules: the sponsor profile plus `references/visual-qa.md`.
**Done when:** the build exits 0 or 2 with every open item listed, output files are newer than their sources, and no page is a flattened image.

### 7. QA
Look at every rendered page image at reading size. Run the content, financial, visual and technical checks in `references/visual-qa.md`, using `build/build-report.json` and `build/render-report.json` as evidence.
**Done when:** the QA report lists every page with its findings, and no high-severity item is open. A build with an open high item, or any bracketed placeholder, is a draft, not deliverable.

### 8. Compare to the register
Check each register row against the exported file, not against the request list.
**Done when:** every row is Implemented (with page evidence from the export) or Pending, Blocked or Superseded (with the reason). If the export cannot be opened, every row stays Pending with the note "export not inspected".

### 9. Report
Give the user:
- What changed, by register id and page, with links to the built files.
- What is pending or blocked, and the missing source for each.
- Decisions needed, in the 1A format (recommended option first, with its confidence).
- The issue log (UNVERIFIED, SPONSOR-DATA, CONFLICTED, DERIVED and SECONDARY rows with their sources).
- File states reported separately: local, saved to a shared store, sent (this skill never sends).
- Access limits: what was not inspected and why.
- A reminder that counsel must review the disclaimers and offering language before anything goes to investors.

## Writing rules

No em or en dashes in any copy. No emojis in any deliverable. American spelling unless the profile says otherwise. Shorten copy without changing a figure, a unit, an assumption or a disclosure, and re-check every shortened sentence that holds a number against the export. Every market statistic carries its source and date on the page. Use "projected" or "targeted" for forward figures; never "guaranteed".

## Scripts (Python 3 standard library, except where noted)

| Script | Does |
|---|---|
| `scripts/om_export.py build FIGURES.json --out-dir DIR` | Writes the frozen export from figures drafted from the user's documents; flags MISSING, UNSOURCED and CONFLICT rows |
| `scripts/om_export.py check DIR [--baseline FILE]` | Verifies hashes, lists flagged rows, cross-checks ratios, lists derivable ratios the export lacks |
| `scripts/build_html.py` | Builds `build/om.html` from export, `content.json` and profile; placeholders for anything missing or flagged |
| `scripts/render.py` | Headless Chrome PDF, page PNGs, and checks for page count, selectable text, embedded fonts, size |
| `scripts/build_pptx.py` | Same build as PowerPoint with native text (needs python-pptx) |

## Reference files (read on demand)

| File | Read when |
|---|---|
| `references/provenance-and-conflicts.md` | Stages 2 to 4: searching sources, labelling evidence, resolving conflicts, placing figures |
| `references/underwriter-export-contract.md` | Stage 4, or when asking `cre-underwriter` or another tool for a frozen export |
| `references/building-the-export.md` | Stage 4 when there is no export: building it from a model, T-12, rent roll or prior OM |
| `references/production-pipeline.md` | Stage 6: editable sources, build order, PowerPoint, Figma |
| `references/visual-qa.md` | Stages 6 and 7: design, content, financial and technical checks, QA report format |
| `references/comment-rounds-and-handoff.md` | Stage 5, any sponsor comment round, and packaging a handoff |
| `references/sponsors/sponsor-profile-template.md` | The First run and "update my setup" |
| `references/sponsors/example-sponsor.md` | A filled, fictional profile to copy from |
| `references/om-acceptance-tests.md` | Before calling any change to this skill complete: run the tests on the fictional example deal |

## Dependencies

| Need | Required? | Notes |
|---|---|---|
| Claude with code execution and file creation | Required | Runs the scripts and writes the files |
| Python 3 | Required | Standard library covers the export, HTML build and checks |
| Chrome or Chromium | Recommended | For the PDF and page images; without it the user prints `om.html` to PDF and visual QA is provisional |
| pypdf or poppler (`pdftoppm`), pypdfium2 | Recommended | Page images and PDF text and font checks |
| python-pptx | For PowerPoint output | `pip install python-pptx` |
| openpyxl | For reading Excel models | Usually present in Claude's code execution |
| Figma connector | For Figma output only | Checked with one read before use |

*Version 1.0.0, 2026-11-27. Public release: First run sponsor profile, export from the user's own documents, HTML, PDF and PowerPoint builds, fictional example deal, acceptance tests T01 to T20.*

Shared free by MBC (mbc-partners.com). Want it set up and customized for your brand, deals and templates? Book a 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
