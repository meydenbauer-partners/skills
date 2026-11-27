# The five proven formats

Each format is a working template in `assets/templates/`. Start from the closest one; do not start from a blank page. All are 800x1000 (4:5, the LinkedIn and Instagram feed shape; it also works as a website section), 6 s loop, 15 fps, colored entirely by the brand kit. Every template ships with clearly marked sample copy for a generic B2B "lead to customer" business; rewrite all of it.

| Format | Template | Best for | Signature motion |
|---|---|---|---|
| Skills grid | `skills-grid.html` | "What we run": up to 12 playbooks, skills or services at once, each with its input tools, the client's step, and its output tools | One card lights at a time across all cards; tool logos light in sequence in the bottom strip |
| Journey route | `journey-route.html` | An end-to-end process (lead to customer, onboarding, order to delivery, claim to payout) with 8 to 16 steps | A dot travels a rail down two columns; one step active at a time; decision steps bright, tool steps muted |
| Isometric stack | `isometric-stack.html` | Architecture: the layers of how a business runs and what each layer does | Packets travel up and down between 3D slabs; layers light in sequence |
| Product flow | `product-flow.html` | One workflow shown inside a realistic app screen (browser, CRM list, chat alert) plus the steps behind it | A row fills, step cards light left to right, a result message slides in |
| Record router | `record-router.html` | Scoring, triage or routing: a record gets checked, scored and sent down one of several paths | Fields type in, a score ring fills, the matching route lights, a stepper advances |

## Choosing

- Many capabilities at once ("show everything we do", "our services", "what our team runs") -> skills grid.
- A sequence with a start and an end ("how we onboard a customer", "from order to delivery") -> journey route.
- How systems fit together ("our stack", "how it all connects", "architecture") -> isometric stack.
- One specific workflow a buyer would recognize in their own tools ("what happens when someone fills our form") -> product flow.
- Deciding between outcomes ("score", "route", "triage", "qualify", "approve or decline") -> record router.

If two fit, pick the one that makes the client's own steps most visible, and say which you chose in one line.

## Anatomy shared by every format

1. Top row: the brand lockup (`{{BRAND_LOCKUP}}`, filled by start.py: logo tile plus name, or the wordmark) left; a count chip right ("16 steps, 8 decisions"). Counts must be true for what is drawn.
2. Headline: `BrandDisplay` 500, two lines max, second line accent italic (`<em>`). 48 to 56 px.
3. Standfirst: one line, 20 words max.
4. Body: the format's main visual.
5. Optional proof row: commented out in each template. Use it only for the brand's `proof_points` in brand.json, each with its label (see content-rules.md). Otherwise keep the neutral key or "How it works" line.
6. Footer: the brand tagline left (`{{TAGLINE}}`), optional mark plus the call to action from brand.json `cta` (or the site url when there is none) right (`.foot .sign`).

## Vertical budget at 800x1000 (1x)

Top row 30 to 62. Headline block ends about 180 to 200. Standfirst about 22. Body gets 620 to 680. Footer occupies 948 to 976. If content overflows: shorten copy first, then reduce card height, then drop a decorative mini-visual. Never shrink body text below 11 px or labels below 9.5 px. If a long brand name or headline breaks the layout, shorten the copy rather than the type.

## Editing a template

- Cards, steps and rows are plain HTML; duplicate or delete them and update the `--i` / `--k` / `--r` index variables that drive the stagger. In `isometric-stack.html` and `record-router.html` the layers, rows, routes and steps are arrays in the script at the bottom; edit those.
- Stagger math: `animation-delay = index * (6 s / count)`. With 12 cards use 0.5 s; with 16 steps 0.375 s; with 8 steps 0.75 s. Keep the active window in keyframes to about `100 / count` percent.
- Logos: `<span data-mark="KEY" data-size="18"></span>`. `brand` is the client's own logo and `brandmark` their mark. Tool keys are the files in `kit/logos/`. Add a missing tool with `scripts/add_logo.py`.
- Step classes: in journey-route, `st hero` is a client decision step and `st tool` a tool step. Keep roughly half of the steps as decisions, or the thesis gets lost.
- A label under a step (`.sk`) can be the client's skill name (`/qualify-lead`), when it runs ("on every reply"), or whose rule it is ("your pricing rules"). Keep it under 24 characters.
