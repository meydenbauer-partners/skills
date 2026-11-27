# Skill standards

A standard for writing Claude and Codex skills that people actually like to use.

## What it does

Use it when you create, edit, review or package a skill, plugin, prompt or agent instruction. It makes every skill:

- Do the work instead of asking about it.
- Ask very few questions, one at a time, each with a recommended answer.
- Never guess. Anything below 95% sure becomes a decision with options like 1A and 1B, or carries a confidence %.
- Onboard new users once, save their setup, and never ask again.
- Ask before any external action, such as sending, publishing or deploying.

It also reviews an existing skill against a short checklist and tells you what fails and how to fix it.

## Getting started

### Claude.ai

1. Download this folder as a ZIP file.
2. Go to Settings > Capabilities. Turn on code execution and file creation.
3. Go to Customize > Skills. Click +, choose Upload a skill, and pick the ZIP file.
4. Start a chat and ask: "Review my skill" or "Help me write a skill for ...".

### Claude Code

Copy the `skill-standards` folder to `~/.claude/skills/`. Then start Claude Code and ask for a skill to be written or reviewed.

### First run

The first time you use it, it asks three questions, one at a time, each with a suggested answer:

1. Who are your skills for?
2. Where do they run: Claude.ai, Claude Code, Codex, or a mix?
3. Any house rules, like tone, spelling or banned phrases?

It saves your answers to `skill-standards-profile.md`, reads them back in one line, and gets to work. It does not ask again. Say "update my setup" to change them. In Claude.ai, download the profile file it gives you and upload it with later requests.

Shared free by MBC (mbc-partners.com)
