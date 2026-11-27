# Design, motion and QA rules

Each rule exists because breaking it produced a rejected draft. The motion rules are what the renderer depends on; ignore them and frames come out wrong.

## Look

- Colors come only from the kit: `var(--bg)`, `--panel`, `--card`, `--card2`, `--line`, `--line2`, `--ink`, `--soft`, `--muted`, the accent family `--teal` / `--teal-hi` / `--teal-deep`, the highlight family `--claude` / `--claude-hi` / `--claude-deep`, plus `--warn` and `--on-accent` (text that sits on an accent fill). For transparency use the triplets: `rgba(var(--teal-hi-rgb),.35)`. Never type a hex value into a template; the next brand would inherit it.
- In SVG attributes and SMIL `values` you may write `fill="var(--teal-hi)"` or `values="var(--line);var(--teal)"`. Browsers do not resolve variables there, so `kit/icons.js` swaps in the real colors on load. CSS keyframes resolve variables natively.
- Type: `'BrandDisplay'` for headlines (500 roman, 400 italic), `'BrandBody'` for text, `'BrandMono'` (or class `mono`) for step labels, counts and small labels. Never name a font family directly in a template.
- Use the accent for text only through `--teal-hi` and the highlight only through `--claude-hi`; those are the contrast-checked versions. `--teal` and `--claude` are for fills, borders and dots.
- Tools appear as logo tiles (`data-mark`), not text names. A one-word caption under a tool is fine only when the logo alone is ambiguous.
- The client's steps are the hero: accent-glass cards, the brand mark, a short label and a 2 to 5 word job. Tools are smaller and muted.
- Realistic product UI beats abstract boxes: window chrome, CRM-style rows, chat messages, calendars, inboxes. Mock data labelled Illustrative.
- One radius system: cards 12 to 14 px, inner panels 8 px, chips full pill, logo tiles about 24% of their size.
- Restrained glow: active state = accent border + soft shadow + at most a 16 px low-alpha accent glow. No neon.
- No decorative background grids, no decorative blinking dots (a dot only for real state like "running" or "live"), no numbered section eyebrows ("Zone 01"). Numbers are fine when they encode a real sequence.
- Cut any mono uppercase label that repeats a nearby title or count.
- Light theme: check that card edges are still visible and that white logo tiles do not disappear into a white background (the tiles carry a faint outline for this).

## Motion (the renderer depends on this)

- Use only CSS animations / keyframes and SVG SMIL (`animate`, `animateMotion`, `animateTransform`). The renderer seeks every animation to each frame time; JS timers, requestAnimationFrame and Math.random will not render correctly. Scripts may build markup and keyframes once at load (see `record-router.html`), never animate over time.
- Every duration divides 6 s (6, 3, 2, 1.5, 1.2, 1, 0.75, 0.5). Stagger with positive `animation-delay` inside 6 s, or negative SMIL `begin`.
- When a keyframe sets a property at the active stop, also set its resting value at the end stops (for example `11%,100%{border-color:var(--line)}`). Missing end values interpolate slowly and leave many items looking active at once.
- Frame 89 must flow into frame 0.
- Motion must explain something: what is active, what moved where, what changed state. One orchestrated sequence beats many unrelated loops.
- Keep moving elements inside their container's box: an element that slides past the canvas edge shows up in `offCanvas` even when it is clipped. Animate `background-position` or `transform` inside an `overflow:hidden` parent that is itself inside the canvas.

## QA before delivering (all of these, every time)

1. Render; the JSON must show `errors: []`, `fontsNotLoaded: []`, `offCanvas: []`. A console error such as "No logo for ..." means a `data-mark` key has no logo: add it with `add_logo.py`.
2. Look at 4 or more frames as images at 2x (for example f0000, f0030, f0060, f0089): text collisions, clipped labels, a description touching a mini-visual, orphan words on their own line, empty dead zones, two items looking active at once, a logo that is blurry or invisible on the background. Fix by reflowing or shortening copy, not by deleting substance.
3. Check the brand: logo crisp, accent color right, headline font looks like the client's site. If the font is a "close match", say so to the user.
4. Re-read every visible string against `references/content-rules.md`. Delete the SAMPLE-COPY comment only when no sample copy remains.
5. Package; GIF 5 MB or less (LinkedIn and most email tools), 800x1000, 90 frames.
6. Show the user the GIF itself (send the file, or serve the output folder over http://127.0.0.1 if their preview pane blocks local files). Never ask them to judge the raw template HTML: many preview panes do not load `kit/` assets from disk, so it looks broken there. The packaged `<name>.html` is self-contained and safe to open anywhere.
