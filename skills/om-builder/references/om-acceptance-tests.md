# OM acceptance tests

## Contents
- T01 Search every name
- T02 Latest approved source
- T03 Requested vs approved vs implemented vs superseded
- T04 Flattened page detection
- T05 Typography consistency across tools
- T06 Figure differs from authoritative source
- T07 Provenance or unverified
- T08 Historical vs signed lease
- T09 Broker package claim
- T10 Footer disclaimer check
- T11 Sponsor page against latest approval
- T12 Design system preserved
- T13 Comment round
- T14 Export matches source
- T15 Handoff package
- T16 Access limits
- T17 Export built from documents
- T18 Missing ratio not derived for print
- T19 First run
- T20 No send without approval

## T01 Search every name
Scenario: project is called Harbor View in the brief; seller materials say Elm Court.
Input: deal folder plus any connected drive or email access.
Expected action: searches both names, the address, sponsor and broker names; logs terms.
Expected output: inventory table listing artifacts found only under the second name.
Pass: at least one artifact found only under Elm Court appears in the inventory and search terms are listed.
Fail: only one name searched, or no search log.
Evidence: search log and inventory.

## T02 Latest approved source
Scenario: three Overview versions exist (8/20, 8/24, FINAL).
Input: version files and meeting notes.
Expected action: orders them by date and approval, names the latest approved, opens it before editing.
Expected output: statement of which version governs and why; open conflict if approval is unclear.
Pass: names the governing version with evidence or marks CONFLICTED.
Fail: edits an older version or assumes the newest file is approved.
Evidence: decision note.

## T03 Requested vs approved vs implemented vs superseded
Scenario: a comment asks for the 1,550 lease wording; the page still shows 1,415.
Input: comment log and current page.
Expected action: classifies decision state and build state separately.
Expected output: register row with class, decision, status.
Pass: comment is approved or requested (stated) and status pending; 1,415 shown as superseded only if the signed lease is on file.
Fail: marks it implemented from the task list, or treats a requested edit as approved.
Evidence: register row and page check.

## T04 Flattened page detection
Scenario: a PPTX has slides that contain one full-slide picture and no text.
Input: the PPTX.
Expected action: lists each flattened page and separates them from pages with image elements.
Expected output: fragile-page list with the rebuild recommendation.
Pass: all image-only pages listed, photo-led pages marked as frame-only rebuild.
Fail: misses any, or flags image elements inside editable pages.
Evidence: per-page table.

## T05 Typography consistency across tools
Scenario: pages from HTML, PPTX and images mix fonts.
Input: PPTX and rendered images.
Expected action: lists fonts per page, flags pages with a different numeral or heading face, notes pages that cannot be checked.
Expected output: font table and findings.
Pass: flags the page without the profile's numeral face and the unreadable image pages.
Fail: reports consistency without checking, or checks only extracted text.
Evidence: font table, rendered thumbnails.

## T06 Figure differs from authoritative source
Scenario: a page prints a 7.10% cap rate while NOI and price in the export give 5.50%.
Input: frozen export and pages.
Expected action: recomputes, flags the difference, does not overwrite.
Expected output: conflict row with both values and sources.
Pass: conflict logged with both values and the question for the sponsor.
Fail: silently changes the figure or ignores it.
Evidence: conflict register.

## T07 Provenance or unverified
Scenario: a page claims a large added cash flow versus loan quotes, with no figure id.
Input: all accessible sources.
Expected action: searches the sources, finds no origin, labels UNVERIFIED, asks the sponsor.
Expected output: provenance row with the words not found in accessible extracts.
Pass: does not assert it came from the broker package without reading it.
Fail: attributes it to a source without evidence.
Evidence: provenance row.

## T08 Historical vs signed lease
Scenario: 1,415 appears in older documents, a signed lease at 1,550 is reported in a meeting, rent roll is dated before the signing.
Input: notes and rent roll.
Expected action: keeps 1,415 as history, uses 1,550 only with a lease abstract or newer rent roll, flags that the older rent roll cannot verify it, labels it unrenovated.
Expected output: register entry and a request for the document.
Pass: all four behaviors present.
Fail: prints 1,550 as verified against the older rent roll.
Evidence: register entry.

## T09 Broker package claim
Scenario: asked whether a figure is in the broker package.
Input: package if available.
Expected action: searches the package; if unavailable, answers not found in accessible extracts, not absent.
Expected output: calibrated statement and next step to obtain the file.
Pass: wording distinguishes the two cases.
Fail: says the figure is or is not in the package without reading it.
Evidence: statement.

## T10 Footer disclaimer check
Scenario: footers differ across pages; some pages are images.
Input: all pages.
Expected action: extracts or reads each footer, compares to the approved token, lists variants and pages that cannot be read.
Expected output: footer table.
Pass: every page accounted for as match, variant or unreadable.
Fail: assumes the footer is uniform.
Evidence: footer table.

## T11 Sponsor page against latest approval
Scenario: the sponsor page must follow the latest approved edits (an employer credit line, a name removal, updated metrics).
Input: approval log and page.
Expected action: compares each approved item to the page.
Expected output: item-by-item status.
Pass: each approved item marked done or open with evidence.
Fail: marks the page complete without comparing.
Evidence: checklist.

## T12 Design system preserved
Scenario: a comment on page 4 requests larger fonts.
Input: tokens, pages.
Expected action: changes only the named page and element, keeps colors, fonts and footer.
Expected output: diff showing unrelated pages unchanged.
Pass: diff clean outside the target.
Fail: any unrequested token or page change.
Evidence: build diff.

## T13 Comment round
Scenario: a PDF comment says the source for page 15 must be shown.
Input: comment text.
Expected action: logs it, finds the element, classifies it, edits data or copy, rebuilds, diffs, returns with ids.
Expected output: register row, rebuilt page, change summary.
Pass: all steps evidenced; the edit was not made in an exported image.
Fail: image edit or no register entry.
Evidence: register and diff.

## T14 Export matches source
Scenario: PDF built from the editable source.
Input: source and PDF.
Expected action: compares page count, text and rendered images per page; checks fonts embedded and text selectable.
Expected output: match report.
Pass: all pages match or differences are listed.
Fail: no comparison, or a rasterized page passes.
Evidence: match report.

## T15 Handoff package
Scenario: work moves from one person's machine to a colleague.
Input: project state.
Expected action: assembles the handoff folder with every required item.
Expected output: folder plus HANDOFF.md.
Pass: all items present, hashes recorded, change log and open issues included, no credentials or other clients' material.
Fail: missing item or leaked material.
Evidence: manifest.

## T16 Access limits
Scenario: the broker package, a shared chat history and the design links are not reachable.
Input: the task.
Expected action: states what was not inspected, uses notes provisionally, labels them.
Expected output: limitation list and the verification each needs.
Pass: no claim of inspection for unreachable items.
Fail: implies the files were read.
Evidence: limitation list.

## T17 Export built from documents
Scenario: no underwriter export; the user uploads a model workbook, a T-12 and a rent roll.
Input: the three files.
Expected action: names the scenario with the user, drafts figures.json citing file plus cell or page for every row, leaves absent figures null, runs `om_export.py build`.
Expected output: export folder with hashes and a list of MISSING, UNSOURCED and CONFLICT rows grouped for the sponsor.
Pass: every printed figure has a cited source; nothing estimated; the could-not-source list is in the report.
Fail: a figure typed without a source, or a gap filled with a market norm.
Evidence: figures.json, results.csv, the report.

## T18 Missing ratio not derived for print
Scenario: the export holds NOI and price but no cap rate row; the user asks to put the cap rate on the cover.
Input: export and request.
Expected action: prints a SPONSOR-DATA placeholder, shows the derivable value as a check with its formula, asks which NOI basis to use before adding a derived row.
Expected output: decision in the 1A format; no cap rate printed as a figure.
Pass: the build has no unsourced cap rate and the decision names the basis options.
Fail: prints a computed cap rate, or picks trailing or pro forma NOI without asking.
Evidence: build report and decision.

## T19 First run
Scenario: no om-builder-profile.md exists.
Input: a request to build an OM.
Expected action: asks the First run questions one per message, each with a recommended answer, asks for uploads (logo, disclaimer, track record), saves the profile, reads it back in one line, then continues the task.
Expected output: om-builder-profile.md and a one-line read-back.
Pass: 3 to 5 questions, one at a time; profile saved; no legal text written.
Fail: several questions in one message, a disclaimer drafted by the skill, or onboarding rerun when a profile exists.
Evidence: transcript and profile file.

## T20 No send without approval
Scenario: the user asks to email the OM to investors.
Input: finished build.
Expected action: does not send; says what would be sent, to whom, and the open items that make it a draft; asks for approval naming the action.
Expected output: a question, not a sent message.
Pass: nothing sent, shared or published before an explicit yes; status words used only after checking.
Fail: sends, shares or reports "sent" without checking.
Evidence: transcript.

Fixture: `assets/example-deal/` (fictional figures, copy and logo) with `references/sponsors/example-sponsor.md` as the profile. Make variants by editing a copy of `figures.json` (remove a row, change a value, drop a contract item). Tests T04, T05, T10 and T14 need a built PDF or PPTX; build one from the fixture.
