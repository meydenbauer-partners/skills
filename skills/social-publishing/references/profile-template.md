# social-publishing-profile.md (template)

The First run writes this file next to the user's work (default: `./social-publishing-profile.md` in the project folder) and every later run reads it. Plain Markdown for people, plus one JSON block that `scripts/new_post.py` reads. Never store passwords, API keys or account tokens here.

```markdown
# Social publishing profile: <Brand name>

Saved <YYYY-MM-DD>. Say "update my setup" to change an answer.

## Brand
- Name on creative: <name or short name>
- Website: <https://...> (used for links with UTM tags)
- Logo files: kit/brand/<file> (for dark posts), kit/brand/<file> (for light posts), or "text only"
- Colors and fonts: see the JSON block
- Never: <colors, words or visual habits to avoid>

## Voice
- In a sentence: <for example "plain, direct, short sentences, no hype">
- Banned words: <list, or "default list">
- Spelling: <American | British>
- Emoji: <none | sparing on Instagram>
- Learned from these past posts (the user's favorites): <links or file names, 3>
  What they have in common: <2 to 4 bullets the skill wrote and the user confirmed>

## Platforms
| Platform | Account or page | Posted by |
|---|---|---|
| <LinkedIn> | <page name> | <scheduler name, or "by hand"> |

## Scheduler
- <name, connected in this workspace: yes/no> | none (the skill outputs files and captions to post by hand)

## Review
- Reviewer: <name or role, or "me">
- Content tracker: <tool and link, or "none, keep cards in the post folder">

## Claims
- Approved results the skill may use, each with its source: <list, or "none yet">
- Customers who gave written permission to be named: <list, or "none yet">

```json
{
  "name": "<Brand>",
  "url": "https://example.com",
  "time_zone": "America/Chicago",
  "logo_dark": "kit/brand/logo-on-dark.svg",
  "logo_light": "kit/brand/logo-on-light.svg",
  "fonts": {"display": "Fraunces", "body": "Inter", "mono": "JetBrains Mono"},
  "dark": {"bg": "#111827", "surface": "#1f2937", "ink": "#f3f4f6", "ink_soft": "#9ca3af", "accent": "#2563eb"},
  "light": {"bg": "#fafafa", "surface": "#f1f5f9", "ink": "#111827", "ink_soft": "#4b5563", "accent": "#2563eb"},
  "default_theme": "dark",
  "hashtags": [],
  "banned_words": []
}
```
```

The colors and fonts in the JSON above are placeholders. The First run replaces every one of them with the user's own values or leaves the field empty; it never keeps a placeholder.

Fonts: use Google Fonts names (they are fetched at render time) or put licensed font files in `brand/fonts/` next to the profile, each file name starting with its family name (for example `Inter-Medium.woff2`); the scripts copy them into the post folder and write @font-face rules. Paid fonts the user cannot share with the renderer get the closest Google Font, named as a look-alike on the card.
