# Seller profile (seller.json)

Created once per seller, reused for every client. It sits next to `proposal-site-studio-profile.md` (the plain-language record of the first-run answers); the build scripts read `seller.json`. Template: `assets/template/example/seller.example.json`. Where to look for both files and how to create them: **First run** in `SKILL.md`.

## Fields

| Field | Meaning |
|---|---|
| `company`, `website` | Footer credit: "Prepared for <client> by <company>" (linked to website). |
| `seller_type` | Default section pack: `ai-workflows`, `marketing-agency`, `it-msp`, `consulting-advisory`, `saas-implementation`. |
| `services[]` | What the seller actually sells. Workflows and examples must map to these. |
| `offers[] {name, summary}` | Productized first steps (pilot, sprint, assessment). The pilot section uses the first. |
| `icp` | Who they sell to; used to judge fit and tone. |
| `engagement_model` | How work is bought (pilot then retainer, fixed fee). Shapes the close and decisions. |
| `proof_points[]` | Only claims the seller approved, each with a source. Empty means no proof claims on the page. |
| `cta {label, url}` | The single outbound action (booking link). |
| `never_recommend[]` | Tools or brands that must never appear in client content (internal-only tools, competitors). The build fails if one appears. |
| `brand` | Path to the seller's own brand.json, used when brand mode is `seller`. |
| `deploy {provider, scope, project_suffix}` | Vercel team slug and project-name suffix. |

## Creating it

The interview is the **First run** in `SKILL.md`, including the seller-brand intake.

Never invent proof points, client logos, testimonials or numbers. Do not put seller pricing on the page unless the user asks.
