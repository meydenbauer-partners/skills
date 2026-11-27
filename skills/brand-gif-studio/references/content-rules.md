# Content rules

These GIFs are public marketing for a real business. Every visible claim must be true, and nothing private may appear.

## The thesis: make the client's own steps the hero

Software tools are commodities anyone can buy. What makes a business different is how it decides: its qualifying rules, its reply playbook, its pricing method, its onboarding checklist, its AI skills or agents. Every GIF should make those decision steps the brightest, most legible element and show the tools as logo tiles around them, as inputs and outputs.

Adapt the wording to the client:
- If they have named skills, agents or playbooks, use their exact names (a mono `/skill-name` label suits Claude or Codex skills).
- If they do not, say "your steps", "your rules", "your playbook", or name the step plainly ("Score fit", "Draft the reply"). Do not invent product names for their process.
- The brand mark (`data-mark="brand"`) marks the client's own steps; tool logos mark tools. Use the Claude, Codex or another AI logo only if the client really uses that AI in the step shown.

## Sources: only what the client gave you or their own site states

- Use facts the user provided in the conversation, files they shared, and their own public website. Nothing else.
- Before you claim a workflow runs, ask or check. If the user describes a process they plan to build, the copy must not say it is live ("how we will onboard" is fine; "runs every day" is not).
- If a key fact is missing (which CRM, how many steps), ask one short question rather than guess, or draw it generically ("your CRM") and say so.

## Numbers and results

- Never invent results, percentages, time savings, revenue figures or customer counts.
- Show a metric only if the user supplied it (saved in brand.json `proof_points`), and label it the way they label it ("Client results", "2025 average", "Internal data"). Keep the label next to the number.
- Counts of what is drawn are fine when they are true for the graphic ("8 steps, 3 decisions").
- Mock durations, scores and timers inside an illustrative UI are fine only behind an "Illustrative" label and only when they do not read as a performance claim.

## Mock people, companies and data

- Mock records make UI feel real. They must be fictional, specific and plausible ("Dana Okafor, VP Growth, Lumen Freight") and carry a small mono "Illustrative" label in the same panel.
- Never use the client's real customers, prospects, employees or deals as mock records, even if you know them. No real email addresses, phone numbers or account IDs.
- Avoid fake precision that reads like a claim ("saved 37.4 hours").

## Third-party logos

- Show a tool's logo only if the client actually uses that tool (nominative use: identifying the software, nothing more).
- Never imply a partnership, certification or endorsement ("official partner", "powered by" with a vendor's logo) unless the user confirms it is true.
- Do not alter, recolor or crop third-party logos beyond fitting them in the tile. Logos are trademarks of their owners.
- If the client uses a tool that is not in `kit/logos/`, add it with `python3 scripts/add_logo.py <workDir>/kit <key> <domain>` and check it looks right.

## Never show

- Competitor names or logos, unless the user explicitly asks for a comparison they can stand behind.
- Customer or prospect names, private deal details, prices quoted to a specific customer.
- Internal URLs, webhook addresses, API keys, credential names, channel IDs, internal people's names.
- Other creators' layouts, wording or branding when the user references someone else's post: take the idea, build an original composition.
- Anything the user marks as confidential.

## Copy

- Plain, short, active voice, sentence case. Write like the client talks on their own site.
- No em or en dashes (use a hyphen, comma or period). package.py refuses them.
- At most one middle dot per line.
- Avoid hype words: revolutionize, game-changing, best-in-class, synergy, leverage (as a verb), disrupt, unlock, empower, cutting-edge, next-level, seamless.
- Headline two lines max; standfirst one line, 20 words max.

## Accessibility

- Text must reach WCAG AA contrast (4.5:1) against its background; make_kit checks the kit colors and prints the ratios. Do not place soft or muted text on accent fills.
- Minimum sizes at 800x1000: body text 11 px, labels 9.5 px, headline 44 px or larger.
- Never use color alone to carry meaning: pair a color with a label or icon (for example "Hot 80+").
- If the GIF goes on a website, give the user a one-sentence alt text describing what it shows, and remind them the MP4 can be paused (GIFs cannot).
