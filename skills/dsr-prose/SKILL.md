---
name: dsr-prose
description: Write the user's daily status report as a short first-person paragraph per project (what was done, then what happens today), built from all Claude Code sessions and cleaned with unslop. Use when the user says "dsr prose", "dsr in sentences", "dsr paragraph", or asks for the DSR in the plain sentence style instead of bullets.
---

# DSR in prose

Writes the user's DSR as plain first-person sentences instead of bullets. The bullet version
lives in the `dsr` skill. This one reuses its session collector and leaves its Word file alone.

## 1. Work out the date

- No date means today. "yesterday" means yesterday. "05/10" means 05 Oct (DD/MM). Days are in IST.

## 2. Gather what happened

Run once per date:

```
python "%USERPROFILE%\.claude\skills\dsr\scripts\collect_sessions.py" YYYY-MM-DD
```

It is read-only and prints every session active that day, across all projects. Use it the same
way as the `dsr` skill: list what was done or decided (results, numbers, files, tickets), fold
relay sessions into the work they served, and never invent anything the transcripts do not show.

## 3. Write one paragraph per project

Each project with work that day gets its own block. Use the project name the user knows
(OneView-Testing and oneview-repo both become OneView). Put the project with the most work first.

Block layout:

```
DSR – DD Mon YYYY
<Project>
<Paragraph>
```

The paragraph:
- First person, 2 to 4 sentences.
- Past tense for what was done: "I went through the docs Siddhesh shared with me, set up the
  environment with my newly created credentials, and explored the Engineering Head persona."
- Say "go through" and "docs" for reading documents ("went through the docs"), not "read",
  "reviewed" or "documents".
- Present or future tense for the plan: "Today I will continue testing the Engineering Head
  persona against the prototype." Take the plan from work left in progress or next steps stated
  in the sessions. If the sessions do not say, ask the user once.
- Spell out names and roles in full ("Engineering Head", not "engg head").
- Keep the numbers (test case counts, pass and fail counts, ticket ids).
- Simple words, few technical terms.

Show each project's block in its own plain-text code block, so each can be copied alone.

## 4. Clean the wording with unslop

Before showing the text, read `~/.claude/skills/unslop/SKILL.md` and edit the paragraphs with its
rules. For a DSR in practice:
- No em dashes, en dashes, parentheses or hyphens used as dashes. Use commas or split the sentence.
- No AI vocabulary, no "-ing" tails, no filler, no forced groups of three.
- Keep facts and numbers exactly as they are.
- Exception: the heading `DSR – DD Mon YYYY` keeps its en dash.

## 5. Saving

Do not touch `Desktop\DSR\Daily_Status_Report.docx` unless the user asks. If they do, tell them
the `dsr` skill's update script writes bullets, and ask whether to store the prose there anyway.
