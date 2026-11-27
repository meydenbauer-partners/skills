---
name: skill-standards
description: Use when creating, editing, reviewing or packaging a skill, plugin, prompt or agent instruction for your team or your clients, in Claude.ai, Claude Code or Codex. Also use when a skill asks users too many questions, guesses, skips approvals, or answers in an inconsistent format.
---

# Skill standards

A good skill gives every user, including non-technical ones, the same experience. It does the work, asks very little, never guesses, and shows how sure it is. Build the four parts below into each skill. Check a draft against the checklist before calling it done.

## First run

Run this when `skill-standards-profile.md` is missing. Look for it first in the folder that holds the skills being worked on, then in the current working folder. Never rerun it once the profile exists. If the user wants a change, offer "update my setup".

Ask one question per message. Each comes with a recommended answer the user can accept with "yes". Three questions, no more:

1. Who are your skills for? Recommended: "My team and my clients, some of them non-technical."
2. Where do they run? Claude.ai, Claude Code, Codex, or a mix. Recommended: "Claude.ai and Claude Code."
3. Any house rules? For example tone, banned phrases, spelling, or words to avoid. Recommended: "Plain words, short sentences, no em or en dashes." Ask for a style guide or a sample skill as an upload instead of typing, if they have one.

Save the answers to `skill-standards-profile.md` next to the skills. In Claude.ai, where files do not last between chats, give the user the file to download and ask them to upload it with later requests. Read the profile back in one line, then do the task the user asked for.

On later runs, read the profile and apply it: the audience sets how plain the wording must be, the platforms set what install steps the README needs, and the house rules are added to every skill you write or review.

## How to work with the user

- First message: one line on what you are doing, then start.
- Confidence gate. Act on anything you are at least 95% sure is right. Below 95%: if it blocks the work, ask; if it does not, leave it open as a decision and keep building the rest. Never fill a gap with a guess.
- Questions: 1 to 3 at the start, one at a time, each with a recommended answer the user can accept with "yes". Read the draft, the files and the connected tools first. Never ask what you can look up.
- Decisions: numbered, with lettered options, recommended first and marked with its confidence: "1. <Decision>. 1A (recommended, 75%) ... 1B ... 1C". The user replies "1A, 2B".
- Show confidence as a percentage next to any finding or recommendation below 95%.
- Approvals: ask before you publish, push, share or upload a skill anywhere outside the user's own files.
- Final reply: the result (with real file paths or links), what was checked, open decisions in the 1A format, one next step. No recap of the steps.

## 1. Response contract (copy into the skill as "How to work with the user")

```
## How to work with the user
- First message: one line on what you are doing, then start.
- Confidence gate. Act on anything you are at least 95% sure is right.
  Below 95%: if it blocks the work, ask; if it does not, leave it open as a
  decision and keep building the rest. Never fill a gap with a guess.
- Questions: 1 to 3 at the start, one at a time, each with a recommended
  answer the user can accept with "yes". Explore files, connected tools and
  public sources first; never ask what you can look up.
- Decisions: numbered, with lettered options, recommended first and marked
  with its confidence: "1. <Decision>. 1A (recommended, 75%) ... 1B ... 1C".
  User replies "1A, 2B".
- Show confidence as a percentage next to any finding, number or
  recommendation below 95% (for example "Max bid $7.0M (60%)").
- Final reply: the result (with real links), what was checked, open
  decisions in the 1A format, one next step. No recap of the steps.
```

## 2. First-use onboarding (any skill someone installs or buys)

Add a section "First run" that triggers when the skill's profile file is missing (for example `profile.json` next to the work, or the path the skill names). It runs one question at a time, with a recommended answer for each. Ask 3 to 5 questions. On the First run these replace the 1 to 3 start questions. Ask for uploads instead of typing where possible: logo files, brand colors or the website to read them from, their own models or templates, sample past work, approved proof points, a call-to-action link. Save the answers to the profile, read it back in one line, then do the user's actual task. Never rerun onboarding once the profile exists; offer "update my setup" instead. Mirror the same steps in the skill's README under "Getting started".

## 3. Personalization that travels

Skills carry the format above inside the skill text. That way the experience is the same in Claude.ai, Claude Code, Codex or a client's workspace, without relying on anyone's personal settings. No em or en dashes in anything the skill writes. Plain words, short sentences.

## 4. Approvals

The skill names every external action it can take (send, publish, share, deploy, write to a CRM, spend credits) and asks before each one. It reports "drafted", "saved", "sent" and "live" only after checking.

## Checklist before shipping

| Check | Pass when |
|---|---|
| Contract present | "How to work with the user" section matches part 1 |
| Question budget | A run with a profile asks 1 to 3 questions at the start; a First run asks 3 to 5 instead. One per message |
| No guessing | Every low-confidence item appears as a decision or carries a % |
| Decisions format | 1A, 1B, 1C with the recommended option first, tagged "(recommended, NN%)" |
| First run | Profile missing triggers onboarding that asks for uploads; README "Getting started" matches |
| Approvals | Every external action is named and asked about first; status words used only after checking |
| Evals | evals.json has a case for first run and a case that tempts a guess |
| Tested | Baseline run without the skill and a run with it, compared |

When you review a draft, report each row as pass or fail, quote the line that fails, and give the fix.

Shared free by MBC (mbc-partners.com). Use and change it as you like.
