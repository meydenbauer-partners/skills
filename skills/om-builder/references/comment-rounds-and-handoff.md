# Sponsor comment rounds and handoff

## Revision register

`revisions.md` in the deal folder. One row per comment. Columns: id, date, author, channel (PDF comment, email, meeting, Figma comment, Figma version, chat), page, exact element, verbatim comment, class (informational, change request), decision state (requested, approved, superseded), build state (pending, implemented), build tag, evidence. A change request stays requested until the sponsor approves the drafted result.

When a deal moves to a new tool (for example PowerPoint to HTML or Figma), seed the register from the sponsor's historical edits first: past PDF comments, meeting notes and earlier version history. Each historical edit gets a row with its original date and source, so the new build can show which past edits it carries.

## Round

1. Log every comment before editing.
2. Find the element in the export, `content.json` or the template (or the Figma frame). Edit there.
3. Only approved change requests change numbers, fees or disclosures. Requested ones are drafted and held.
4. Rebuild, then diff figures, text, page count and fonts against the last approved build. Unrelated pages must not change.
5. Return the revised PDF to the user with the list of comment ids addressed and any open questions for the sponsor.
6. Record approval. Tag the build (git tag, a dated copy of the build folder, or a named Figma version). Keep the previous approved PDF; never overwrite it.
7. If a comment cannot be applied because a source is missing, mark it blocked and name the missing source.

## Handoff package

One folder, named `<deal>-om-handoff-vN`, saved locally. Sharing it with anyone is an external action: ask first.

1. `HANDOFF.md`: current state, open decisions, who owns what, how to rebuild.
2. `skill-version.txt`: name and version of `om-builder`, and of `cre-underwriter` when it wrote the export.
3. `data/frozen/`: results file, model file, `export.sha256`.
4. `sources/`: seller package, operating statements, rent roll, third-party source PDFs, plus `manifest.csv` (file, origin, date received, pages used).
5. `content/`: `content.json` and the counsel-approved disclaimer and footer text with the review date the user gave.
6. `design/`: the sponsor profile, logo and any template. Project colors and fonts live here.
7. `images/`: images with provenance records and source-file or design links.
8. `build/`: latest PDF, PPTX, HTML and the QA report.
9. `revisions.md`: the register and change log.
10. `open-issues.md`: conflicts, the source of each and who must answer.
11. `test-run.md`: acceptance test results on this build.

Project facts (names, figures, brand) live in the handoff. Reusable rules live in this skill. Never include credentials, private chats or another deal's or sponsor's material.
