# Brand GIF Studio

An Agent Skill for Claude.ai, Claude Code and Codex that turns a plain request into a looping animated marketing graphic in your own brand.

You type something like:

> Make an animated graphic of how we onboard a new customer, for our website. Our site is example.com. We use HubSpot, Slack and Notion.

and get, in `./gif-studio-output/`:

- `onboarding.gif`: 800x1000, 6-second loop, under 5 MB (LinkedIn, website, email)
- `onboarding.mp4`: smaller, sharper web embed
- `onboarding-poster.png`: still image for link previews
- `onboarding.html`: self-contained animated page (fonts and logos built in)

## Getting started

### Install

- **Claude.ai:**
  1. Go to Settings > Capabilities and turn on code execution and file creation.
  2. Zip the `brand-gif-studio` folder (the ZIP should contain the folder, with `SKILL.md` inside it).
  3. Go to Customize > Skills, upload the ZIP and make sure the skill is turned on.
  4. Start a new chat and describe the GIF you want. The Claude.ai sandbox may not have Chromium, ffmpeg or open internet access; the skill checks first and tells you exactly what is missing. Claude Code on your own computer is the most reliable place to render.
- **Claude Code:** copy the `brand-gif-studio` folder into `~/.claude/skills/` (or a project's `.claude/skills/`). Start a new session.
- **Codex:** copy the folder into `~/.agents/skills/`. Start a new session; invoke it as `$brand-gif-studio` or just describe what you want.

### First run

The first time you use it for a brand, the skill sets up your brand profile. This happens once per brand.

1. If it knows your website, it reads it and drafts your colors, fonts and logo.
2. It asks 3 to 5 short questions, one at a time, each with a suggested answer you can accept with "yes":
   1. Your company name and website, if it doesn't know them yet.
   2. Your logo. Upload a PNG or SVG.
   3. Your brand colors, fonts (headline, body and mono) and, if your site doesn't make it obvious, dark or light theme. Upload a brand guide or paste hex codes.
   4. Results you approve for GIFs, with their label. Upload a case study or paste them, or say "none for now".
   5. A call to action for the footer, for example "Book a call" and a link, or "none, show my website".
3. It saves your answers to `./gif-studio-output/<brand>/brand-gif-studio-profile.md` (and the matching `kit/brand.json` the scripts read), reads them back in one line, and makes the GIF you asked for.

After that, every request for the same brand goes straight to the build. To change an answer, say "update my setup". In Claude.ai, files do not last between chats: download `brand-gif-studio-profile.md` and your logo after the first run, and upload them with later requests so the skill skips the questions.

It never posts, uploads, emails or deploys anything, and never installs software on your computer, without asking you first.

## What it does

1. Reads your brand from your homepage: colors, fonts (Google Fonts), logo and name. You confirm or correct it in one line, or supply your own brand kit.
2. Builds a reusable brand kit and checks text contrast against accessibility guidelines (WCAG AA).
3. Picks one of five tested layouts: a grid of your playbooks, a step-by-step journey, a layered system diagram, a workflow inside a realistic app screen, or a scoring and routing view.
4. Writes the copy from what you tell it, with your own steps as the hero and your tools shown as logos.
5. Renders, checks every frame, and packages the files. Nothing is posted or published.

## Requirements

- Node.js 18+, Python 3.9+, ffmpeg
- Playwright with Chromium: `npm i -g playwright-core && npx playwright install chromium-headless-shell`
- Optional: Pillow (`pip install pillow`) to read your logo's color
- Internet access for the brand intake and font download (works offline with a hand-written brand file and system fonts)

The skill runs `scripts/doctor.sh` first and tells you exactly what is missing.

## Example prompt

> Make a LinkedIn GIF showing what happens after someone books a call with us, up to a signed proposal. Our site is example.com; we use Calendly, HubSpot, Gmail and Google Drive.

## Licenses and trademarks

- Fonts are downloaded from Google Fonts only; all are licensed under the SIL Open Font License or Apache 2.0, which allow embedding them in the output. Do not add paid font files.
- Product logos in `assets/kit/logos/` and `assets/kit/icons.js` (HubSpot, Slack, Stripe and others) are trademarks of their owners. They are used only to depict integrations with tools a business actually uses, with no implied endorsement or partnership.
- Tool icons that fall back to vector marks come from Simple Icons (CC0).
- Results you show must be your own, supplied by you; the skill never invents metrics.

Shared free by MBC (mbc-partners.com).
