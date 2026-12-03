---
name: dsr
description: Write the user's DSR (daily status report) for a day from ALL Claude Code sessions (every project — OneView, OneView MCP, ProofHub, Stessa, …), in their approved bullet format with a separate DSR block for each project, and add it to their running Word file Desktop\DSR\Daily_Status_Report.docx. Use when the user says "DSR", "give me dsr", "dsr for today/yesterday/05/10", "daily status report", or asks to update the DSR doc.
---

# DSR — daily status report from all sessions

Produces the user's DSR for one or more days, in the exact format they approved, and keeps one
Word document updated with every day's DSR.

## 1. Work out the date(s)

- No date → today. "yesterday" → yesterday. "05/10" → 05 Oct (DD/MM).
- "05/06" has meant **two days of the current month** (05 and 06 Oct) — when a pair like that
  could be either two days or a DD/MM date, go by context, or ask once.
- Days are in IST.

## 2. Gather what happened — from every session, not just this one

Run, once per date:

```
python "%USERPROFILE%\.claude\skills\dsr\scripts\collect_sessions.py" YYYY-MM-DD
```

It prints, for each session active that day (all projects): the user's requests, messages
between sessions, and the assistant's own summaries. Read-only.

From that, list what was actually **done or decided** (results, numbers, files, tickets) —
not the back-and-forth. Use the assistant summaries for outcomes. If a session only relayed a
message for another session (e.g. the oneview-repo session answering a question from the QA
session), fold it into the work it served rather than listing it separately. If something was
started but not finished that day, keep it and say in plain words that it is still in progress (no parentheses). Don't invent anything that
isn't in the transcripts; if an outcome is unclear, leave it out or ask.

## 3. Write it in the approved format — a separate DSR block for each project

Each project that had work that day gets its **own full DSR block**: the date heading is
repeated, then the project name on its own line (no bullet), then that project's bullets:

```
DSR – 05 Oct 2026
OneView
• Completed the QA Health Check and updated the sheet.
• Prepared the RTM, release checklist, sign-off, status report, QA guide, test strategy and RCA log.
DSR – 05 Oct 2026
OneView MCP
• Retested 3 fixes: 2 passed and 1 was reopened (department access).
DSR – 05 Oct 2026
Stessa
• Wrote 68 onboarding test cases for the GitHub automation flow and noted 14 gaps against the FRD.
```

Rules (the user corrected towards these — keep to them):
- Heading: `DSR – DD Mon YYYY` (en dash), **repeated above every project's block** (user's
  correction, 21 Oct 2026: not one date heading with project sub-headings under it).
- **One block per project**: use the project name as the user knows it (the session's project
  folder name tidied up: "OneView-Testing" and "oneview-repo" both go under `OneView`; the
  ProofHub ticket session is not a project, so fold its work into the project the tickets
  belong to). Order the blocks with the project that had the most work first. Skip projects
  with no work that day. Don't repeat the project name inside every bullet; the line under the
  heading carries it.
- One `• ` bullet per item. Each bullet is **one plain sentence, 1–2 lines**, past tense,
  starting with a verb (Completed, Prepared, Ran, Automated, Retested, Wrote, Logged, Fixed…).
- Simple words, few technical terms. Keep the numbers (counts, pass/fail) — they matter.
- Group related small items into one bullet; aim for roughly 2–6 bullets **per project**.
- Several dates → date blocks oldest first, each date with its project blocks.
- If the user asks for "combined" or "one list", give one block for the date with no project
  line and name the project inside each sentence (the older format).

Show it in chat **inside plain-text code blocks** (```), so the "•" bullets survive copy-paste.
**Give each project's DSR block in its own separate code block** (user, 29 Oct 2026), so each can
be copied on its own. Never put several projects in one code block. Each block still starts with
its own `DSR – DD Mon YYYY` heading. With several dates, still one code block per project per date.

### 3c. Stessa uses a different format (user, 29 Oct 2026)

The **Stessa** block is NOT a plain bullet list. It answers three questions, in this order, with
the question as a plain line and the answers as `• ` bullets under it (same wording rules as
above: one plain sentence, 1 to 2 lines, past tense for today, no dashes/parentheses, /unslop):

```
DSR – 29 Oct 2026
Stessa
What did you work on today?
• Wrote 68 onboarding test cases for the GitHub automation flow.
What are you planning to work on tomorrow?
• Automate the onboarding flow and close the 14 gaps with the team.
Any blockers / dependencies?
• None.
```

- Today's bullets come from the sessions, as usual (2–6 bullets).
- Tomorrow's plan: take it from work left in progress or next steps stated in the Stessa
  sessions. If the transcripts do not say, ask the user once instead of inventing it.
- Blockers / dependencies: only what the sessions show (waiting on access, a fix, a doc, an
  answer). If nothing is mentioned, write `• None.` Never invent a blocker.
- All three questions are always present, even if the answer is "None."
- Other projects (OneView, OneView MCP, …) keep the plain bullet format from section 3.
- In the Word file, write the Stessa block with `### ` lines for the questions:

```
## Stessa
### What did you work on today?
Wrote 68 onboarding test cases ...
### What are you planning to work on tomorrow?
Automate the onboarding flow ...
### Any blockers / dependencies?
None.
```

### 3b. Clean the wording with /unslop before showing it

The user wants every DSR to go through `/unslop` (the skill at `~/.claude/skills/unslop/SKILL.md`,
which only runs when it is called by name). After drafting the bullets, read that file and edit
the bullets with its rules, then show and save the cleaned version. In practice for a DSR:
- No em dashes, en dashes, parentheses or hyphens used as dashes inside bullets. Use commas or
  split the sentence. Write counts in plain words ("6 in Offboarding and 2 in GitHub").
- No AI vocabulary (additionally, crucial, enhance, ensure, robust, leverage, showcase…), no
  "-ing" tails like "ensuring…", no filler, no forced groups of three, no sycophantic or
  chatbot phrases.
- Keep the facts and numbers exactly as they are; only the wording changes.
- **Exception:** the heading `DSR – DD Mon YYYY` keeps its en dash, because that is the format
  the user approved. The "•" bullet marker stays too.
- Still one plain sentence per bullet, 1 to 2 lines, past tense, starting with a verb.

## 4. Update the Word file

Write the day's entry to a UTF-8 file in the scratchpad, one line per bullet (without the "•"),
with each project's name on its own line starting with `## ` (for example `## Stessa`, then
that project's bullets); the script prints the date heading again above every project, then:

```
python "%USERPROFILE%\.claude\skills\dsr\scripts\update_dsr_doc.py" --date YYYY-MM-DD --bullets-file <file>
```

- Default document: `C:\Users\Coditas-Admin\Desktop\DSR\Daily_Status_Report.docx` (created on
  first use). Pass `--doc <path>` only if the user names another file.
- Same layout as in chat (Arial): bold date heading repeated per project, the project name in
  bold under it, then "•" bullets. A file with no `## ` lines still works and gives one plain
  block for the date. Entries stay in date
  order; re-running a date **replaces** that date's entry, so corrections don't duplicate it.
  Everything else in the document is left untouched.
- If it says the file is open in Word, ask the user to close it and run again.
- When the user changes the wording afterwards ("in short", "add X"), update the doc again
  with the final version — the doc should always hold what the user approved.

Finish with the plain-text block and one line saying the doc was updated (with its path).
