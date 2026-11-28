# social-publishing

An Agent Skill for Claude that turns a topic into finished social posts in your own brand: on-brand visuals, a separate caption for each platform, alt text, a source list and a review card. It schedules posts only when you say yes and only through a scheduler you have connected. With no scheduler, it hands you files and captions to post by hand.

You type something like:

> Make a LinkedIn and Instagram post about our new onboarding checklist. Our site is example.com.

and get, in `social/<date>-<slug>/`:

- `post.png` at 1080 x 1350, plus a phone-size preview and a safe-zone overlay
- `captions/linkedin.txt` and `captions/instagram.txt`, each written for its platform
- `alt.txt`, `sources.md` and `card.md` (the review card)

## Getting started

### Install

- **Claude.ai:** go to Settings > Capabilities and turn on code execution and file creation. Then go to Customize > Skills, click +, choose Upload a skill, and upload `social-publishing.zip`.
- **Claude Code:** copy the `social-publishing` folder to `~/.claude/skills/` (or a project's `.claude/skills/`) and start a new session.

### First run

The first time you ask for a post, the skill sets up your profile. This happens once.

1. If it knows your website, it reads it for your name, logo, colors, fonts and tone, and checks which scheduler and image tools you have connected.
2. It asks up to 5 short questions, one at a time, each with a suggested answer you can accept with "yes":
   1. Your logo (PNG or SVG) and brand colors, or your website to read them from.
   2. Three past posts you liked, yours or anyone's. It sums up what they share and checks with you.
   3. Which platforms, and which account on each.
   4. Which scheduler you use, if any. "None" is fine.
   5. Who approves posts, and any results or customer quotes you are cleared to use, with their source.
3. It saves your answers to `social-publishing-profile.md`, reads them back in one line, and makes the post you asked for.

After that, requests go straight to the work. To change an answer, say "update my setup".

## What it does

1. Lists the sources for every fact before writing anything. No source, no claim.
2. Picks the right tool for each visual: HTML templates for anything with words (image models garble text), an image or video model only for text-free scenes (for example Higgsfield or ElevenLabs, if you have one connected), animation for "how it works" posts.
3. Writes a separate caption for LinkedIn, Instagram, Facebook, X or Threads, each with its own hook, length, hashtags and link handling.
4. Fact-checks every claim in a separate pass. A failed check holds the post.
5. Checks captions for dashes, banned words, length, hashtags and phrases copied from past posts.
6. Shows a review card. Nothing is posted, scheduled or saved to another tool without your yes.

## Requirements

- Claude with code execution (Claude.ai) or Claude Code.
- Node 18+ with Playwright and a Chromium (`npm i -g playwright && npx playwright install chromium`), Python 3.9+.
- Optional: an image or video tool and a scheduler, connected to Claude. The skill checks what is connected each run and works without them.
- Internet access to load Google Fonts, or licensed font files in `brand/fonts/` next to your profile (file names start with the family name, for example `Fraunces-SemiBold.woff2`). They are copied into each post folder and loaded with @font-face.

## Licenses

- Use fonts you are licensed to embed; Google Fonts are fine.
- Music: free licensed music only. On Instagram and Facebook, add tracks from the Meta Sound Collection when posting.
- Results and quotes you show must be your own and cleared; the skill never invents them.

Shared free by MBC (mbc-partners.com). Want it set up and customized for your brand and platforms? Book a 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
