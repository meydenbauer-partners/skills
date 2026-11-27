# Proposal Site Studio

A Claude skill that turns "make a proposal site for acme.com" into one branded, sourced web page for a named client or prospect. After a discovery call it can also build a post-call brief page and a deal data room. It builds locally and deploys to Vercel only after you approve.

See it first: `assets/template/example/` holds a full reference build for Quillfield Orchards, a fictional company with illustrated placeholder images, and `assets/postcall/example/` holds a fictional post-call brief and data room.

## Getting started

The first time you use it, the skill sets up your profile. This happens once.

1. It reads your company website and drafts your services, offers and ideal client.
2. It asks 3 to 5 short questions, one at a time, each with a suggested answer you can accept with "yes":
   1. Your website, if it doesn't know it yet. No site is fine: it asks what you sell instead.
   2. Your call-to-action: the button label and your booking link. It never invents a link.
   3. Proof points you approve. Upload case studies or paste links, or say "none for now".
   4. Tools, brands or competitors it must never name on a client page.
   5. Your own brand, only if pages should wear it. Upload your logo and give your brand colors, or name your website.
3. It saves your answers to `proposal-site-studio-profile.md` (plain words) and `seller.json` (what the build scripts read), in `~/.config/proposal-site-studio/` unless you name another place. It reads them back in one line, then builds the page you asked for.

After that, every request goes straight to the build. To change your answers, say "update my setup".

### Install in Claude Code

Copy this folder to `~/.claude/skills/proposal-site-studio/` (or your project's `.claude/skills/`). Then ask: "Make a proposal site for <client website>."

### Install in Claude.ai

1. Zip this folder so the zip contains `proposal-site-studio/SKILL.md` at its top level.
2. In Claude.ai, open Settings, then Capabilities, and make sure code execution and Skills are turned on.
3. Under Skills, choose Upload skill and pick the zip.
4. Start a chat and ask: "Make a proposal site for <client website>." The first run starts.
5. Claude.ai may not keep files between chats. When the first run finishes, download `proposal-site-studio-profile.md` and `seller.json` and upload them at the start of later chats (or add them to a Project's knowledge) so the setup is not asked again.

## What it asks before acting

It never deploys, publishes, shares a link or doc, sends anything, spends credits (for example Firecrawl scrapes) or pushes code without asking you first. Drafts on the page are marked unsent.

## Requirements

Python 3 with Pillow, Node with Playwright for screenshots, and the Vercel CLI for deploys.

## License

MIT. The example companies, people, properties and figures are fictional. The example images are simple original illustrations.

Shared free by MBC (mbc-partners.com).
