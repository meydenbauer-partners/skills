# MBC free skills for Claude

Free, ready-to-install skills from MBC (mbc-partners.com). Each one does one job well. Download it, upload it to Claude, and use it today.

| Skill | What it does | Download |
|---|---|---|
| [Pre-Call Brief](skills/pre-call-brief/SKILL.md) | Turns a name and a company into a one-page brief before a call: background, dated news, what they likely care about, questions worth asking | [pre-call-brief.zip](dist/pre-call-brief.zip) |
| [Post-Call Brief](skills/post-call-brief/SKILL.md) | Turns call notes or a transcript into a recap, next steps with owners and dates, open questions and a follow-up email | [post-call-brief.zip](dist/post-call-brief.zip) |
| [Brand GIF Studio](skills/brand-gif-studio/SKILL.md) | Turns a plain-language request into an animated GIF, MP4, poster and web version in any company's brand, read from its website | [brand-gif-studio.zip](dist/brand-gif-studio.zip) |
| [Proposal Site Studio](skills/proposal-site-studio/SKILL.md) | Turns "make a proposal site for acme.com" into a one-page site in the client's brand, with sourced content and an animated workflow explorer; also builds a post-call brief page and a deal data room | [proposal-site-studio.zip](dist/proposal-site-studio.zip) |
| [CRE Underwriter](skills/cre-underwriter/SKILL.md) | Underwrites a multifamily acquisition from the buyer's seat: max bid at your IRR hurdle, debt sizing and DSCR, fees and promote, sensitivities and a GO, GO-AT-PRICE or PASS call with confidence labels | [cre-underwriter.zip](dist/cre-underwriter.zip) |
| [OM Builder](skills/om-builder/SKILL.md) | Builds an offering memorandum, investment overview or teaser in your brand as HTML, PDF or PowerPoint; every figure cites its source and gaps are flagged, never filled | [om-builder.zip](dist/om-builder.zip) |
| [Social Publishing](skills/social-publishing/SKILL.md) | Turns a topic into on-brand posts: visuals made with the right tool, a separate caption per platform in your voice, a fact check against sources and a review card before anything is scheduled | [social-publishing.zip](dist/social-publishing.zip) |
| [Skill Standards](skills/skill-standards/SKILL.md) | A standard for writing skills that do the work, ask very little, never guess and ask before acting; also reviews a draft skill against a checklist | [skill-standards.zip](dist/skill-standards.zip) |

Want Word, PowerPoint, Excel or PDF files? Those skills come from Anthropic and are already built into Claude. See [anthropics/skills](https://github.com/anthropics/skills).

## Getting started (about 5 minutes, on a computer)

1. Download the skill's ZIP file above. Don't unzip it.
2. Open Claude at claude.ai and go to **Settings > Capabilities**. Turn on **Code execution and file creation**.
3. Go to **Customize > Skills**, click **+**, then **Upload a skill**, and choose the ZIP.
4. Make sure the skill is switched on. Then ask Claude something like "prep me for my call with..." and it runs on its own.
5. The first time, it asks three quick questions, one at a time, with a suggested answer for each. Pre-Call Brief asks what you sell (upload a one-pager or share your website if you have one), who you usually meet and what you always want checked. Post-Call Brief asks your name and role, your usual next step after a good call and for a past follow-up email to match your voice. It saves your answers and never asks again unless you say "update my setup".

Works on Claude's free plan and every paid plan. On a Team or Enterprise plan, your admin may need to allow skills first.

Using Claude Code or another coding agent?

```
/plugin marketplace add meydenbauer-partners/skills
/plugin install mbc-call-briefs@mbc-skills
/plugin install mbc-creative@mbc-skills
/plugin install mbc-proposals@mbc-skills
/plugin install mbc-real-estate@mbc-skills
/plugin install mbc-social@mbc-skills
/plugin install mbc-skill-builder@mbc-skills
```

or with the open skills installer:

```
npx skills add meydenbauer-partners/skills
```

## Want us to set it up for you?

Book a free 15-minute call: https://calendly.com/dougsandstedt/15-minute-call
You'll need to be at a computer for the call.

## Layout

```
skills/<skill>/SKILL.md     the skill itself
skills/<skill>/evals.json   test prompts we check it against
dist/<skill>.zip            the file you upload to Claude
```

MIT licensed. Use and change these as you like. MBC is not affiliated with Anthropic.
