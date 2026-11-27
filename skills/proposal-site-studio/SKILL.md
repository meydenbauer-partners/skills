---
name: proposal-site-studio
description: Build a one-page, client-branded proposal or playbook website for a prospect or client from plain language ("make a proposal site for acme.com", "turn our Gamma/Notion/notes into a branded site for <client>", "client deliverable site", "branded playbook page", "pitch microsite", "deploy a client-branded workflow guide on Vercel"). Also builds a post-call brief page and a deal data room after a discovery call. Reads the seller's profile and the client's website plus any docs, picks the right section pack for the seller's services, pulls the client's brand (colors, fonts, logo, photos), writes sourced content with real worked examples and a systems inventory, builds a static page with an animated workflow explorer, screenshots it at three widths, and deploys to Vercel only when the user approves. Use whenever someone wants a web page made for a specific client or prospect, even if they say "landing page", "one-pager", "microsite" or "proposal" instead of "site". Not for animated GIFs or generic marketing pages with no named client.
---

# Proposal Site Studio

Turns "make a proposal site for <client>.com" into one static, branded, sourced page: hero, a four-step supervised pattern, client context, three real starting accounts or opportunities, a dark tabbed workflow explorer with the signature "trellis" animation, a 30-day pilot with pass criteria, a required "systems we know about" inventory, decisions before day one, and one call to action. Reference build: `assets/template/example/` (Quillfield Orchards, a fictional company with illustrated placeholder images).

Run scripts by their full path in this skill folder; keep project files in the user's project (default `./proposal-sites/<client-slug>/`), never in the skill.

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
  recommendation below 95% (for example "Max bid $7.0M (60%)").
- Final reply: the result (with real links), what was checked, open
  decisions in the 1A format, one next step. No recap of the steps.

On a normal run (profile present) the start questions are about this client only: the client's website if it is not in the request, which documents to use, and brand mode if the request is unclear.

## First run

Triggers when `proposal-site-studio-profile.md` is missing. Look for it in the project folder, then `~/.config/proposal-site-studio/`, then a wrapper skill's preset. In Claude.ai, also look in the conversation's uploaded files and the project knowledge. Found: read it back in one line ("Selling as <company>, CTA <label>, <brand mode> brand") and go to the workflow. Never rerun the first run once the profile exists; offer "update my setup" instead.

Missing: run a short interview, grill-style. Explore first: once you know the seller's website, read it (homepage, services, about) and draft `company`, `services`, `offers`, `icp`, `engagement_model` and `seller_type` from it. Then ask what is still missing, **one question per message**, each with a recommended answer the user can accept with "yes". Ask 3 to 5 questions (these replace the 1 to 3 start questions), in this order, skipping any the user or the site already answered, and ask for uploads instead of typing where possible:

1. **Your company website**, if you don't have it (everything else is drafted from it). "No site" is an answer: leave `website` empty. If there is no site, or the site does not load or lacks services, offers or seller type, ask one follow-up for what they sell and how clients buy it, recommending the nearest `seller_type` pack. The follow-up counts toward the 5.
2. **The call-to-action**: button label and booking link. Required. Recommend "Book a call" plus the booking link found on their site; if none was found, ask for the link and never invent one.
3. **Approved proof points**, each with its source: ask them to upload case studies or paste links. Recommend "none for now"; an empty list means no proof claims on the page.
4. **Tools, brands or competitors never to name** in client content. Recommend "none".
5. **Your own brand for seller mode**: upload a logo file and give brand colors, or name the website to read them from. Recommend "no, use each client's brand". If yes, run `python3 scripts/intake.py <seller-site> <sellerDir> [--logo file://<absolute path of the upload>]`, where `<sellerDir>` is a `seller-brand/` folder next to the profile, and set `brand` to the absolute path of `<sellerDir>/brand.json`.

Save two files to `~/.config/proposal-site-studio/` unless the user names a place:
- `proposal-site-studio-profile.md`: the answers in plain words, one line each, with the date and the source of each answer (user, accepted recommendation, or the page it came from).
- `seller.json`: the same answers in the machine format the build scripts read (fields: `references/seller-profile.md`).

In Claude.ai, where files may not persist between conversations, offer both files as downloads and tell the user to upload them (or add them to the project knowledge) next time so the first run is skipped. Read the profile back in one line, then do the task they asked for. Done when both files exist with `company`, `website` (empty when there is no site), `services`, `seller_type`, `cta.label`, `cta.url`, `proof_points` and `never_recommend` set from the user, an accepted recommendation or a source (empty lists allowed), and the user has seen the read-back. Ask about a Vercel team only at step 7, when they ask to deploy.

## Workflow

1. **Seller profile.** Read `proposal-site-studio-profile.md` and `seller.json` (see First run). If the profile exists but `seller.json` does not, rebuild `seller.json` from the profile without asking.

2. **Client analysis.** Read the client's website and every document the user gives (Gamma, Notion, transcripts, notes, decks). Classify client type and industry, then choose the section pack that matches the SELLER's services: `references/playbooks/` (default `ai-workflows.md`; also `marketing-agency.md`, `it-msp.md`, `consulting-advisory.md`, `saas-implementation.md`). Method, source ranking and the systems inventory rule: `references/client-analysis.md`. Record every system or tool named in any source.

3. **Brand mode.** Default `client` (page wears the client's brand). Use `seller` only when asked or when the profile says so. Client intake:
   - Preferred: Firecrawl scrape with `formats: ["branding"]` (and `images` if offered). Firecrawl spends the user's credits: ask once before the first scrape in a conversation. Save the JSON, then
   - `python3 scripts/intake.py <url> <projectDir> --firecrawl branding.json` (works without Firecrawl too).
   It writes `brand.json`, trims the logo, downloads and resizes photos, and self-hosts fonts (brand serif mapped to a free family: Garamond to EB Garamond, etc.). Show the user colors, fonts, logo and photo roles in one line each and confirm. Replace every `PLACEHOLDER` alt text with a real description after looking at the photo.
   In seller mode pass the seller's brand.json as `--brand` and the client's as `--photos`.

4. **Write `content.json`.** Follow `references/content-schema.md` and the chosen playbook. Per team tab: a 6-step flow (`input`, `claude`, `skill`, `review`, `team`, `output`), ONE real worked example (named public account or opportunity, sources, contacts by public role only, an unsent draft) and a 3-item library. Mark every step a packaged skill would perform as `"kind": "skill", "skill": "/skill-name"`. Fill `systems` with every system found, each `confirmed` / `public` / `not_established`, with its source. Anything below 95% confidence becomes a decision in the 1A format or carries a percentage; never a guess.

5. **Build.** `python3 scripts/build.py --content content.json --brand brand.json --seller seller.json --out site/ [--photos client-brand.json]`. It refuses em or en dashes, placeholder text, unknown source keys, wrong step counts, unmarked drafts, missing contact caveats, an empty systems section, seller never-recommend terms, empty alt text and missing files. Fix the content, not the checks.

6. **QA.** `node scripts/shoot.cjs site/ shots/` serves over http://127.0.0.1 (file:// blocks fonts), screenshots 1440/820/390 plus every tab, and prints console errors, failed requests, overflow and missing alt as JSON (exit 1 on any). Look at every screenshot yourself before reporting. Checklist: `references/qa-and-deploy.md`.

7. **Deploy only with approval.** Building is local. Before any deploy, ask: "Deploy <site/> to Vercel as <project> under <team>? This publishes a public (noindex) URL." and wait for a yes in this conversation. If the profile has no `deploy.scope`, ask for the Vercel team (one question) and save it. Then `bash scripts/deploy.sh site/ <client-slug><suffix> --scope <team> --confirm-deploy` links, deploys to production, curls every asset (200) and the source files (404), and prints the URL. Report "live" only after those checks pass.

## Approvals

Ask before each external action, and report "drafted", "saved", "sent" or "live" only after checking:
- Deploying or publishing a page (Vercel or any other host).
- Sharing anything: a page link, a Google Doc set to "anyone with link", a file.
- Sending or posting anything to the client or anyone else. The skill never sends; drafts on the page are marked unsent.
- Spending credits (Firecrawl scrapes, paid APIs).
- Committing or pushing to a repository.

## Post-call mode (brief + data room)

After a discovery call, the page is a post-call brief rather than a proposal: call recap, "pick a starting point" cards, the modules that fit the prospect, and an optional deal data room on a second page. A wrapper skill or the user decides the content; this engine renders it.

```
python3 scripts/brief.py brief.json --out site/index.html --brand brand.json --seller seller.json [--logo URL]
python3 scripts/dataroom.py dataroom.json --out site/dataroom/index.html --seller seller.json [--logo URL]
node scripts/shoot.cjs site/ shots/
```

Without `--logo` the header shows the seller's company name from seller.json. Schemas: `references/brief-schema.md`, `references/dataroom-schema.md`. Reference build: `assets/postcall/example/` (fictional Tamsin Creek Residential, sold by the fictional Ashby Pike Advisory; its seller.json is in the same folder). Both builders fail on em or en dashes, unsafe links, never_recommend terms in page text, and data room leads without sources. The brief's data room card embeds `/dataroom` and auto-scrolls it; it pauses on hover and stops under reduced motion. Deploy both pages as one site, never one without the other, and only after the approval in step 7.

## Rules (the build enforces most)

- No em or en dashes anywhere. `noindex, nofollow` on every page.
- Label research: "Public-source research prepared <date>; not <client>'s internal plan." Label figures "Illustrative" or "Synthetic figures, not <client> data". No invented metrics; targets say "a test target, not a forecast".
- Contacts are public roles with a source, described as "relevant people, not verified decision makers". Drafts are marked "Not sent" or "Unsent draft".
- One outbound CTA intent, from seller.json. Hero buttons are in-page anchors only.
- Seller credit only in the footer: "Prepared for <client> by <seller>".
- Never drop systems information found in the sources; unknowns go in as `not_established`.
- Never name a seller `never_recommend` term in client content.
- Never invent proof points, client logos, testimonials, booking links or numbers.
- Keep text short: one idea per line, lead with the outcome.

## Design (details: `references/design-rules.md`)

One light page with one deliberate dark section for the workflow explorer. Signature trellis: a wire, six step posts lighting in sequence and a travelling dot (CSS keyframes, 6 s loop, paused offscreen, vertical under 768 px, removed under reduced motion). Radius: cards 12, inner tiles 10, buttons 8, pills full. All tab panels render without JS. Brand tokens are CSS variables generated from brand.json; never hardcode client colors in the template.

## Files

- `scripts/intake.py` website to brand.json and assets. `scripts/build.py` content + brand + seller to `site/`. `scripts/shoot.cjs` QA screenshots. `scripts/deploy.sh` Vercel deploy and checks (refuses to run without `--confirm-deploy`).
- `assets/template/` page.html, style.css, app.js; `example/` fictional Quillfield content, brand, illustrated images and a fictional seller.
- `references/` content-schema, design-rules, qa-and-deploy, seller-profile, client-analysis, playbooks/, brief-schema, dataroom-schema.
- Post-call mode: `scripts/brief.py`, `scripts/dataroom.py`, `assets/postcall/` (brief.css, brief.js, dataroom.css, example/).

Requirements: Python 3 with Pillow, Node with Playwright (`playwright-core` + a cached Chromium or `CHROME=`), Vercel CLI for deploys. Network for intake: the client site, its image CDN, cdn.jsdelivr.net. The page loads icons from unpkg.com and the post-call pages load Inter from Google Fonts.

Shared free by MBC (mbc-partners.com).
