---
name: social-publishing
description: Make on-brand social posts end to end for any company. Takes a topic or brief, makes the visuals with the right tool for each job (HTML brand templates for anything with words on it, an image or video model only for text-free scenes, animation tools for motion), writes a separate caption for each platform (LinkedIn, Instagram, Facebook, X, Threads) in the brand's own voice, fact-checks every claim against a source, and builds a review card. Schedules only after a yes and only through a scheduler the user has connected; with no scheduler it hands over ready-to-post files and captions. Use whenever someone asks for a social post, carousel, cover image, Reel, captions for several platforms, a week of posts, or "post this on LinkedIn and Instagram", even if they never say "skill" or "brand".
---

# Social publishing

Turns one topic into a finished, checked post set: visuals, one caption per platform, alt text, a source list and a review card. Publishing is a separate step that needs a yes. Brand, voice, platforms, scheduler and reviewer come from `social-publishing-profile.md`, built once on the First run.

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

## First run

Runs when `social-publishing-profile.md` is missing from the project folder (or the path the user gives). It happens once. When the profile exists, read it back in one line ("Posting as <name> on <platforms>, <scheduler or by hand>, reviewed by <reviewer>") and go to the Workflow. Never rerun it; offer "update my setup" instead, which re-asks only the question the user names.

Explore first: if you know the website, read its homepage and about page for name, logo, colors, fonts and tone; look at the user's public profiles on the platforms they name; check which scheduler and image tools are connected in this session. Then ask what is still missing, **one question per message**, each with a recommended answer the user can accept with "yes". Ask at most 5, in this order, skipping what you already know with high confidence:

1. **Brand.** "Upload your logo (PNG or SVG, one for dark and one for light backgrounds if you have both) and your brand colors, or give me your website and I will read them." Recommend what you detected from the site, naming any font that is only a close match; with nothing detected, recommend "text logo for now" and ask for one accent color.
2. **Voice.** "Paste or link 3 past posts you liked, yours or anyone's." Recommend the three strongest posts you found on their own accounts. Summarize in 2 to 4 bullets what the three share (length, hook style, formality, emoji) and confirm.
3. **Platforms.** "Which platforms, and which account on each?" Recommend the accounts you found.
4. **Scheduler.** "Which scheduler do you use, if any?" Recommend the one you see connected; else recommend "none, give me files and captions to post by hand".
5. **Review and proof.** "Who approves posts before they go out, and do you have results or customer quotes you are cleared to use (upload a case study or paste them with their source)?" Recommend "I approve, and no results yet".

Save the answers to `social-publishing-profile.md` using `references/profile-template.md`, including its JSON block (copy logo files into a `brand/` folder next to the profile). Every color, font and logo field holds the user's value, a high-confidence detection, or stays empty; never keep a template placeholder. Read the profile back in one line, then do the task the user asked for. Done when the file exists, the JSON block parses, and the user has seen the read-back.

## Workflow

1. **Intake.** Settle topic, goal, platforms (from the profile), target dates and any slot or series it belongs to. If the user has a content tracker, read the matching item.
2. **Sources first.** List every fact the post will state as [S1], [S2] with publisher, title, date and link. A fact with no source does not go in the post. If the brief depends on an unsourced number, ask for the source (recommended answer: "drop the number and make the point without it").
3. **Check tools.** Run the tool check below and say in one line which visual tools are live.
4. **Make the visual(s)** using the model routing table. Look at every render yourself (full size, phone size, safe-zone overlay) and fix until `render_still.cjs` prints `"ok": true` and nothing looks crowded.
5. **Write captions**, one per platform, from scratch for each, following `references/platforms.md`. Write alt text from the final image.
6. **Fact-check gate.** Run the fact-check pass below. Any FAIL holds the post.
7. **Mechanical checks.** For each caption: `python3 scripts/check_caption.py --platform <p> --history references/ --history <past posts file> <caption file>`, adding `--american` if the profile says American spelling and `--banned` with the profile's banned words.
8. **Review card.** Build it from `references/review-card.md` and show it. Save it to the content tracker only after a yes; otherwise keep `card.md` in the post folder.
9. **Reviewer.** Wait for "Approve" or "Fix" from the reviewer in the profile. Apply fixes, rerun steps 6 and 7, show v2.
10. **Schedule or hand over.** With a scheduler: see Scheduling. Without one: hand over the post folder (media named per platform, one caption file per platform, alt text, suggested times in the profile's time zone) and a checklist for posting by hand.
11. **After publish.** If the user wants, verify each live post (right account, caption, media renders, video plays to the end, links work) and update the tracker after a yes.

Save work under `social/<YYYY-MM-DD>-<slug>/` in the project unless the user names a place: `post.html`, renders, `captions/<platform>.txt`, `alt.txt`, `sources.md`, `card.md`.

## Model routing (the right tool for each job)

| Job | Use | Why | Fallback |
|---|---|---|---|
| Anything with words on it: covers, quote and stat cards, carousels, announcements, team spotlights | HTML template rendered to PNG: `scripts/new_post.py` then `scripts/render_still.cjs`, using the profile's colors, fonts and logo | Image models garble text, drift off-palette and invent logos. HTML gives exact type, color and spacing | Always available where Node and a Chromium exist |
| Motion that explains a process ("how it works") | An animation skill if installed (for example a brand GIF studio skill), else HTML/CSS animation recorded to MP4 | Words stay crisp; motion explains steps | Static carousel |
| Photo-like scene with no words | An image model that is connected in this session. Examples: Higgsfield, ElevenLabs image generation, Canva, Figma. Prompt for no text, no logos, no signage, in the brand's light and palette. Then use the image as the `.photo` layer of the HTML template and put every word in HTML | Image models are good at mood, bad at type | Typographic post without a photo |
| Short video (Reel, LinkedIn video, 6 to 20 s) | A video model or editor that is connected. Examples: Higgsfield, ElevenLabs video, Descript for cutting real footage. Titles and end card made in HTML | Video models for motion only | Animated MP4 from HTML, or a still |
| Music | Free licensed music only. On Instagram and Facebook, the Meta Sound Collection added in the composer at posting time | No license risk, no paid subscriptions | Silent with burned-in captions |
| Captions, alt text, card | The current Claude Sonnet when called from an automation (`claude-sonnet-5-5` as of Nov 2026). In an interactive session, the session model | Voice and length control at a reasonable cost | Any current Claude model |
| Fact-check pass | A separate pass that sees only the draft and the source list, on the current Claude Sonnet at high effort, or a subagent. Claude Opus for posts that name customers or carry numbers | A second reader that did not write the draft catches more | In-session, line by line, noted on the card |
| Visual QA | Read the rendered PNGs (full, phone, safe zone) and video frames including the last | Catches crops and collisions scripts miss | Never skip |

Model ids change. If an id above errors, use the current Sonnet or Opus from the API's model list.

Generating images or video usually spends credits. Say how many generations you plan and ask before the first one in a session. Never repeat a generation call to retry.

### Tool check (step 3)

Look at the tools actually available in this session; never guess a tool name or claim one you cannot see. Note any connected image or video generator, design tool, video editor and scheduler, and whether `node` and a Chromium work for `render_still.cjs`. Report one line, for example: "Visual tools live: HTML renderer and one image model. No video tool, so motion posts use HTML animation." A listed tool that fails to authenticate counts as not connected.

## Captions

- Read `references/platforms.md` first. Each platform gets its own caption written for that feed: different hook, length, rhythm, hashtags and link handling. Never trim one into another.
- Write in the profile's voice, using what the three liked posts share. Do not copy their sentences.
- This skill contains no sample captions on purpose: worked examples get copied into every post. Describe the register to yourself, then write fresh. Do not reuse a hook, opener or closing line from a recent post.
- Every number, name, place, date or "first/only/most" claim carries its [S#] in your draft. Strip tags from the final caption and keep the list on the card.
- Customer names, quotes and results only when the profile lists them as cleared, with their source.
- No em or en dashes in captions or creative unless the profile allows them (the default is none).

## Fact-check gate

A separate pass with two inputs only: the captions plus the text on the creative, and the source list. For each claim: which source, does the source say exactly this, is it recent enough for the post. Also check places, attributions, job titles and company descriptions. PASS or FAIL per claim. Any FAIL blocks the card; there is no advisory mode.

## Approvals

These are the only external actions this skill takes. Ask before each, in one line, naming the target. Say "drafted", "saved", "scheduled" or "published" only after reading the result back.

| # | Action | Ask |
|---|---|---|
| 0 | Spend image or video generation credits | "Generate up to N images with <tool>?" |
| 1 | Write the draft or card into a content tracker | "Save this card to <tracker item>?" |
| 2 | Upload media to the scheduler and schedule posts, then update the tracker with the scheduled ids and later the live links | "Schedule '<title>' on <account> <time> and <account> <time>, and update the tracker?" |
| 3 | Anything else public or account-level: post now, edit or delete a live or scheduled post, change a bio, reply or comment | Ask separately each time |

The reviewer's approval of the content is not the scheduling yes. A yes for one post never covers another. A run with nobody to answer (a scheduled or background run) never uploads, schedules, publishes, edits, deletes or writes to a tracker; it drafts locally and reports what is ready.

## Scheduling (after approval 2)

1. One scheduler only. Read the scheduler's queue around the target date first. If this post is already scheduled anywhere, stop and report.
2. Confirm the account ids from the scheduler's own account list; never from memory.
3. Upload media and run the scheduler's validation for each platform with its own caption, if it has one.
4. Create one scheduled post per platform with its own caption and time.
5. Read each back and compare caption, account, time and media to the card.
6. Update the tracker (status, date, scheduled ids), as covered by the yes.
Platforms the scheduler does not cover get a paste-ready packet for posting by hand.

## Files

| File | Use |
|---|---|
| `references/platforms.md` | Per-platform caption and media specs, safe zones, alt text |
| `references/review-card.md` | Card layout and review rules |
| `references/profile-template.md` | The profile the First run writes |
| `assets/templates/post.html` | HTML post template, filled from the profile |
| `scripts/new_post.py` | Start a post at a size and theme in the user's brand |
| `scripts/render_still.cjs` | Render to PNG, plus phone and safe-zone previews, with checks |
| `scripts/check_caption.py` | Dashes, banned words, limits, hook length, hashtags, copied phrases |

Shared free by MBC (mbc-partners.com). Want it set up and customized for your brand and platforms? Book a 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
