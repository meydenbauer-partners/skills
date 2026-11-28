# Review card

The review card is what the reviewer named in the profile reads to approve or fix a post. Show it in the conversation first. Write it into the content tracker only after the user says yes to that write. With no tracker, save it as `card.md` in the post folder. Keep it to one screen per platform.

## Layout

```
REVIEW · <Content Title> · release #<n>
<Platform> <weekday Mon D, HH:MM, time zone> · <Platform> <...>
Status: Draft, waiting on <reviewer>

CREATIVE
<file name> · <W x H> · <still | carousel N slides | MP4 Ns>
Made with: <route from the model table, e.g. "HTML template, dark" or "image model photo + HTML overlay">
Previews: full size, phone size, safe-zone overlay

INSTAGRAM caption (<chars> chars, <n> hashtags)
<caption>

LINKEDIN caption (<chars> chars, <n> hashtags)
<caption>

FACEBOOK caption (only if planned)
<caption>

ALT TEXT
<one or two sentences>

SOURCES
[S1] <publisher, title, date, link>  used for: <which line>
[S2] ...
Permission on file: <yes, where | not needed (no named customer or person)>

CHECKS (done by the skill)
Dashes 0 · banned words 0 · American spelling · hooks within the fold · hashtags within limit
Every number and name tied to a source · freshness <n> days at publish
Renders clean: fonts loaded, nothing off canvas, grid crop and phone size checked
Animation: last frame checked (or n/a)
Copied phrases: none found against references/ and recent captions

FOR THE REVIEWER
1. Headline and footer readable at phone size?
2. Caption matches the artwork?
3. Links and bio link go to the right page?
4. Video or GIF: watched through the last frame in the native preview?
Reply: "Approve" or "Fix: <what>".

OPEN DECISIONS (if any)
1. <decision>. 1A (recommended, NN%) ... 1B ...
```

## Rules

- A card with any open FAIL from `check_caption.py` or `render_still.cjs` is not ready for review. Fix first.
- The reviewer's "Approve" is the content approval. Scheduling still needs the yes of the person running this session, naming the post, accounts and times (see SKILL.md, Approvals).
- If the reviewer asks for a fix, change only what they named, rerun the checks, and post a new card marked "v2". Keep the old card.
- Show times in the profile's time zone.
- If the reviewer is the user, the card is still worth showing: it is the last look before anything goes public.
