---
name: bug-workflow
description: End-to-end OneView bug workflow — from a short bug description you give in chat, through checking it against requirement docs/flows/designs/repo, to a detailed row in OneView_BugSheet.xlsx, to a ProofHub ticket. Use this whenever the user gives a short/informal bug description and wants it turned into a properly-documented defect (not just "log this bug" — that's the lighter-weight bug-logging skill for evidence already in the Bugs folder). Also use when the user says things like "log this as a bug and raise a ticket", "file this properly", "same as the proofhub session does", or references this workflow by name. Always ask for the session's setup context (req docs, flows, designs, repo) the first time this skill loads in a session — never assume it carries over from a different skill or a prior session.
---

# OneView bug workflow: description → sheet row → ProofHub ticket

This turns a short, informal bug description into a fully-documented defect: a detailed row in
`OneView_BugSheet.xlsx`, confirmed with the user in chat, then a matching ProofHub ticket. It
exists because a one-liner like "search box loses focus" is not enough to act on — someone has
to translate it into exact repro steps, expected vs. actual behavior, and the right module/
severity, grounded in what the product is actually supposed to do. That grounding is the whole
point: guessing at expected behavior produces bug reports nobody can trust.

## How to ask the user questions — interactive, one at a time

Whenever this workflow needs an answer from the user (setup context, "is this really a bug?",
which sheet is authoritative, which Google Sheet tab, whether to upload to Drive, whether to
add a test case, ticket confirmation, anything), use the `AskUserQuestion` tool — not a plain
text question in chat:

- **One question per call, one by one.** Wait for the answer before asking the next; later
  questions often depend on earlier answers.
- **Give 2–4 concrete options** with a short description each, putting your recommended option
  first marked "(Recommended)". The user can always pick "Other" to type a custom answer (a file
  path, a URL), so don't add an "Other" option yourself.
- For questions that need a path or URL with no sensible options (e.g. the Drive folder link),
  offer the values already known from memory/earlier in the session as options, plus "Other".
- Don't ask what you can find out yourself (repo, sheet, docs, ticket history), and don't ask
  things the user already answered this session.

## Setup — do this once, the first time this skill loads in a session

Before touching any bug, ask the user for what you don't already have in this conversation.
Don't assume last session's answers still hold — file locations and access drift (this project
has already had two copies of `OneView_BugSheet.xlsx` diverge from each other once). Ask one
question at a time, interactively, as described above:

ProofHub access is already available in every session — don't ask for it. Ticket field mapping
is in "Our ProofHub ticket format" below.

1. **Requirement docs, flows, and designs** — file paths, Drive/Figma links, or a doc name you
   should search for. You need these to judge expected behavior, not just transcribe what the
   user says is wrong.
2. **Repo access** — is there a codebase you can read (local checkout, or read access some other
   way)? Optional, but if it exists, use it: confirming a bug against the actual implementation
   (not just the UI) catches things live-testing alone would miss.
3. **The live bug sheet's real path** — confirm which `OneView_BugSheet.xlsx` is canonical right
   now. Don't guess from memory; multiple copies have existed in this project before.

If the user says "same as before" or "you already have this," it's fine to proceed on memory —
but say what you're assuming so they can correct you before you act on it.

## Per-bug loop

Repeat this for each bug the user brings you.

### 1. Take the short description

The user will give you something brief and informal — a sentence, maybe a screenshot reference.
Don't write the sheet row from this alone.

### 2. Check it against what you have

Use whatever setup context you collected: requirement docs, flows, designs, and the repo if
available. You're trying to answer two questions — what's the actual current behavior, and
what's the behavior actually supposed to be per the spec/flow/design, not per assumption. If the
two genuinely disagree, that's your bug. If they don't — if what the user
flagged turns out to match the spec, or you can't find grounds to call it wrong — say so and ask
before logging anything. A previous session in this project learned that lesson the hard way:
don't reframe or reinterpret what the reporter said the bug *is*, but do push back if the
evidence doesn't support it being a bug at all.

**Also check test coverage now (silently — don't raise it yet):** once the bug is confirmed real,
look for an existing test case covering the behavior, in both places:
- **Automation scripts** — grep `src/test/java/**/tests/` (and the page objects) for the TC ID,
  the feature/screen, and the key assertion or message the bug is about.
- **Test case sheets** — search the relevant workbook(s) in the project root for the same
  (Module 1 file `Module 1 Skill Mapping and Evaluation Test Cases.xlsx`, `Training Programs Test
  Cases.xlsx`, `OneView Trainings Module Test Cases.xlsx`, catalogue/MCP workbooks) — pick by the
  bug's module, and search by TC ID, title, steps and expected result. Read-only here.

Record the outcome for step 8: covered in both / covered in only one / covered in neither (note
the matching TC ID and test method where found). A test that exists but asserts the wrong thing,
or is `enabled = false`/known-issue, counts as "covered, but note it" — mention that in step 8.

### 3. Write the detailed row into the bug sheet

Compose all the fields a one-liner never has: Steps to Reproduce (numbered), Test Data (if
relevant), Expected Result, Actual Result, Severity, Module Affected, Environment. Use the next
available `DEF_NN` number — check the sheet for the actual highest number in use, including any
retired/removed rows, rather than assuming it's sequential.

**Never edit the xlsx by regenerating it wholesale** — this sheet carries manually-added Drive
hyperlinks and comment infrastructure that a full rewrite (openpyxl, or any tool that rebuilds
the file from scratch) will silently destroy. Instead, do it as five explicit steps — the bundled
script only handles the middle one; the unzip/rezip/validate steps are plain Bash/PowerShell
calls, done directly rather than nested inside the script (a script that shells out to
`powershell.exe` from inside `node` hits sandbox permission restrictions that a direct tool call
doesn't):

1. `unzip -o -q <bug-sheet.xlsx> -d <scratch>/unzipped` — and unzip a **second**, untouched copy
   to `<scratch>/orig` for the diff check in step 4.
2. Build `row-data.json` with the 18 fields the script expects (see the comment at the top of
   `scripts/append_bug_row.js` for the exact shape), then run:
   ```
   node scripts/append_bug_row.js <scratch>/unzipped <row-data.json>
   ```
   It edits `sheet1.xml` and `sharedStrings.xml` in place and prints which row it used.
3. Rezip `<scratch>/unzipped` into a new xlsx **with forward-slash paths** — `ZipFile.CreateFromDirectory`
   writes backslash paths on Windows and corrupts the package; build the zip manually via
   `ZipArchive`/`CreateEntry` instead (same PowerShell snippet used throughout this project).
4. Validate before trusting it: diff every file in the rezipped result against `<scratch>/orig`
   — only `xl/sharedStrings.xml` and `xl/worksheets/sheet1.xml` should differ, and `sheet1.xml`
   should differ *only* at the row you just added (strip that row from both copies and confirm
   the rest matches byte-for-byte). Then open it with `System.IO.Packaging.Package` and confirm
   the part count matches the original.
5. Only once both checks pass: back up the live file (copy it to something like
   `OneView_BugSheet_backup_<date>.xlsx`), then copy the validated result over it.

If anything in steps 3–4 looks off, stop and say so — don't force the write. This mirrors how
every bug sheet edit in this project has been done safely so far; it's not extra
caution for its own sake, it's what's kept months of manually-curated hyperlinks and comments
intact through dozens of edits.

### 4. Ask how evidence is attached

Two ways of attaching evidence are supported — **Drive link** and **embedded in the workbook**.
Never pick one yourself and never assume it from an earlier bug: always ask, with the
interactive question tool (a multiple-choice question with the options below, never a plain-text
question), as its own question *before* the step 5 confirmation, specific to *this* bug.
Options:
- **Embed in the workbook's Evidence tab** — see "Evidence embedded in the workbook" below.
- **Drive link in the Attachments column** — then ask a follow-up multiple-choice question:
  **Upload it for me** (OneView only — see "OneView only: Drive evidence upload"; ask for the
  local file path if you don't have one) / **I'll send a link** (they paste it via "Other" or in
  chat).
- **Both** (embed and Drive link)
- **No attachment for now** — log the row without it rather than blocking, but circle back if
  they say they'll send it later.

General rule for this whole skill: whenever you need a decision or input from the user, ask it
with the interactive question tool and offer concrete options to choose from (they can still type
their own via "Other"). Don't ask open-ended plain-text questions when options can be listed.

**OneView project only:** instead of just asking for a link, first offer to upload the evidence
for them — see "OneView only: Drive evidence upload" below. For any other project, ignore that
section and ask for a link as above.

### 5. Show the logged entry and wait for confirmation

Paste the row's key fields back into chat (Defect ID, Title, Steps, Expected, Actual, Severity,
Module) so the user can check it before anything goes to ProofHub. Then ask for confirmation with
the interactive question tool — a single question, asked only after the Drive question in step 4
is resolved — e.g. "Entry looks right — create the ProofHub ticket in 'Bugs for Module 1'?" with
options **Yes, create it (Recommended)** / **No, I want changes** (they say what via "Other").
Do not write these as a plain-text list of questions in chat, and never bundle step 4 and step 5
into one message. Do not create the ProofHub ticket until they explicitly confirm — a typo or a
misread spec caught here is free; caught after a ticket exists, it's not.

### 6. Create the ProofHub ticket

Once confirmed, create the matching ticket using the session's existing ProofHub access and the exact
format below. If it's been a while since this was last confirmed, or the ProofHub side has
changed process, sanity-check against a recent real ticket before trusting it blindly.

### 7. Display the finished bug in chat for final review

This is always the last thing you do for each bug. After the ticket is created, print the bug
back to the user **with every detail that was logged in the ticket** so they can review it and
ask for changes. Build it from what was actually sent (re-read the ticket via `GET` if there's any
doubt — but for display only, never reuse that GET'd description as a PUT base), not from memory.
Show, in this order:

- **Ticket:** ProofHub ticket ID/link, and the list it was posted to
- **Title** (exactly as in the ticket)
- **Description**
- **Steps to Reproduce** (numbered)
- **Expected Result**
- **Actual Result**
- **Severity** and **Environment**
- **Labels** (as resolved in ProofHub)
- **Assignees** (resolved names; call out any name that was skipped as unmatched)
- **Attachments** (links as they appear in the ticket, or "none")
- **Sheet row:** Defect ID, plus sheet-only fields not sent to ProofHub (Module Affected,
  Priority, Status, Test Data)

Plain readable text, not raw HTML. End by asking whether anything needs changing. If they request
edits, update both the sheet row (via the safe five-step process) and the ticket (`PUT`, one
field at a time), then show the updated bug again.

### 8. Test-coverage question (very last thing, after the final review)

Report the coverage result from step 2 in one or two lines, e.g. "Test coverage: no existing test
case in the sheets or the automation scripts" or "Covered by TC_TRAINING_052 / `fooShouldBar` in
`TrainingBatchTests`, but the sheet row has no automation".

- **Covered in both** → just state it with the IDs; ask nothing.
- **Missing from either one or both** → ask: "This bug has no test case in {the sheet / the
  automation / either}. Want me to add one?" Never add anything on your own initiative.
- **If the user says yes**, add it to **both** (fill only the side that's missing if the other
  already has it):
  1. **Test case sheet** — follow the `test-case-generation` skill's workbook format (TC ID /
     Objective / Preconditions / Steps / Expected / Actual / Status / Attachments), taking the next
     free TC ID in that workbook's own numbering (check the actual highest, don't assume), derived
     from the bug's steps/expected result. Edit the xlsx with the same safe unzip → edit XML →
     manual-ZipArchive-rezip → validate → backup-then-copy process as step 3 (never regenerate the
     workbook wholesale; back it up first; never delete existing backups).
  2. **Automation** — follow the `oneview-automation` skill: Page Object Model, `@Test` with
     `groups` + `description` tagged with the new TC ID, `Log.step`, no direct-URL employee
     navigation, test people only, put it in the right existing test class and suite. If the bug
     is still open the test is expected to fail — mark it per the repo's known-issue convention
     (see `testng-known-issues.xml`) rather than leaving the regression suite red. Compile it,
     and run it against UAT (not local) when the user wants verification.
  3. Link the two: put the TC ID in the bug sheet row / ticket comment only if the user asks, and
     report back the new TC ID, the test class + method, and the files changed.

## Evidence embedded in the workbook (all projects)

Used when the user picks "Embed" (or "Both") in step 4. Format matches the global CLAUDE.md
"Bug log format — how evidence is attached":
- The bug workbook has a separate **Evidence** tab. Each bug gets its own heading there (S No /
  Defect ID + title, identical to the row's title) with that bug's screenshots embedded as images
  directly beneath it, in step order. Never mix different bugs' screenshots under one heading.
- In the bug's main row, the **Evidence** (or Attachments) cell holds the label "Evidence" as an
  internal link to that heading on the Evidence tab — no external URLs. If the sheet has no
  Evidence tab yet, ask (multiple choice) whether to create it before doing anything.
- This is an edit to the xlsx: use the same safe five-step edit as step 3 (unzip → edit XML →
  manual rezip → validate → backup-then-copy), never regenerate the workbook, and get the user's
  yes for the specific change first. Needs local image file paths from the user.
- For ProofHub, attach the same screenshots to the ticket directly (no Drive link needed). With
  "Both", the Drive link also goes in the ticket's Attachments section as usual.

## OneView only: Drive evidence upload

**Scope:** applies only when this session is working on the OneView project (OneView bug sheet,
OneView repo/ProofHub lists). If the project is anything else, skip this section entirely — do not
offer it, do not mention it.

**Trigger:** ask first, per bug. In step 4, offer: "Want me to upload a screenshot/recording to
Drive and put the link in the sheet?" Only proceed on a yes, with a local file path the user gives
(or one you captured for this bug). Never upload anything on your own initiative.

**Setup (once per session, only if they say yes):** ask for the Drive folder URL to upload into
and the Google Sheet URL. The link always goes into **both** the local bug sheet and the Google
Sheet, in the Attachments column of this bug's row. Don't reuse a folder or sheet from a previous
session without stating it first.

**Which Google Sheet tab:** if the sheet has multiple tabs, decide the tab yourself from the bug's
Module Affected (match it to the tab names and to where existing bugs of that module sit). Ask the
user which tab only when you can't tell confidently — no matching tab, several plausible tabs, or
the module is ambiguous. Never guess silently; when you do decide on your own, say which tab you
picked and why in the final report.

**Sync rule — local xlsx and Google Sheet must stay identical in row count and Defect IDs:**
- *Before* touching either file, read the Google Sheet tab (via `get_page_text`/`read_page`) and the
  local sheet, and compare the number of data rows and the list of Defect IDs. If they already
  differ, stop and report the exact differences (rows only on one side). Don't write to either
  until the user says which is authoritative — this project has had copies diverge before.
- *After* the bug's row is written to both, re-count: both must have the same number of rows (old
  count + 1) and the same highest DEF_NN, with this bug's row present on both sides. If not, stop,
  show the mismatch, and don't create the ProofHub ticket until it's resolved.
- Report both counts in the final summary.

**Steps (Chrome extension; load the `mcp__claude-in-chrome__*` tools via ToolSearch first, and
start with `tabs_context_mcp`):**
1. Open the Drive folder in a new tab and upload the file with the extension's `file_upload` tool
   against Drive's upload input. Wait until the file appears in the folder listing.
2. Get the share link: right-click the file → Share → Copy link, and confirm the access level with
   the user (default: leave the folder's setting; ask if it needs "anyone with the link").
   Read the link from the dialog rather than assuming the clipboard worked.
3. Put the link in the Attachments cell of this bug's row in **both** places:
   - **Local xlsx:** go through the safe five-step edit in step 3 above — never rewrite the file
     wholesale.
   - **Google Sheet:** open the tab chosen per "Which Google Sheet tab", find the row by Defect
     ID, select its Attachments cell and paste the link, then verify the cell content. If this
     bug's row isn't there yet, add it with the same field values as the local row (see the sync
     rule above), then paste the link.
4. Verify both cells hold the same link, and run the post-write sync check from the sync rule
   above, then continue to step 5 (show the entry) and step 6 (create the ProofHub ticket, with the link in its Attachments section). The explicit
   confirmation in step 5 still applies before the ticket is created.
5. In the final report (step 7), include the file name, the link, both places it was pasted, and
   the tab used. If any browser step fails twice, stop and ask rather than retrying.

## Our ProofHub ticket format

**Title:** Just `{Defect Title}` — no Defect ID prefix (this changed 2026-08-26; older tickets
still show `{Defect ID} | {Defect Title}` — don't copy that pattern from an old example).

**Description:** Raw HTML, always this exact structure:
```
<b>Description:</b><br>{Description, HTML-escaped, \n→<br>}<br><br>
<b>Steps to Reproduce:</b><ol><li>step1</li><li>step2</li>...</ol><br>
<b>Expected Result:</b><br>{Expected Result}<br><br>
<b>Actual Result:</b><br>{Actual Result}<br><br>
Severity: {Severity} | Environment: {Environment}
```
If the sheet's Attachments cell has one or more real `http(s)://` links, append:
```
<br><br><b>Attachments:</b><br><a href="{link}">{link}</a>{<br><a>... per additional link}
```
Drop non-URL Attachments values (bare filenames) rather than linkifying them — a filename in
`href` is a dead link. **When later updating a description, never reuse a GET'd description as
the base for the PUT** — ProofHub's GET returns it HTML-entity-escaped, so reusing it double-
escapes and corrupts the formatting. Only ever PUT freshly-built raw HTML from the sheet row.

**Labels:** Resolve the sheet's Labels column (comma-separated) against ProofHub's
workspace-wide label list (`GET /labels` — there's no per-project variant in v3). Typical combo:
`Bug` (or `Enhancement`) + area (`Frontend`/`Backend`/`BE Bug`) + severity as its own label
(`High`/`Medium`/`Low` — not a dropdown field).

**Assignees:** `Reported by` + everyone in `Assigned to` (comma-separated), each resolved to a
ProofHub person ID via `GET /people` matched on `first_name + " " + last_name`. No fuzzy
matching — an unmatched name gets skipped and flagged to the user, never guessed. If a sheet's
`Assigned To` is genuinely blank and names appear in `Comments` instead, that's sometimes a
mistaken entry meant for assignees — confirm per-sheet before merging it in, don't assume.

**List:** `271564294134` ("Bugs for Module 1") is the current one. `271554036186` was only ever
used for the first batch (DEF_01–08) — don't post new tickets there.

**Field mapping** (sheet column → ProofHub field):
- Defect Title → title
- Description + Steps to Reproduce + Expected Result + Actual Result + Severity + Environment →
  description (template above)
- Attachments (URLs only) → description's Attachments section
- Reported by + Assigned to → assignees (combined)
- Labels → labels
- Module Affected, Priority, Status, Test Data → sheet-only, never sent to ProofHub

**API gotcha:** `POST .../tasks/{id}` does not update a ticket — it silently creates a duplicate.
Only `PUT` (same URL, no `.json` suffix) updates, and updating one field at a time is safest
(`{"description": "..."}`, `{"stage": <id>}`, `{"labels": [...]}` as separate calls, not merged).

## Notes from this project's history worth carrying forward

- This project has had **two copies of the same-named bug sheet diverge** across different
  folders/sessions, with defect numbers renumbered independently on each side. If you're ever
  unsure which copy is authoritative, ask — don't silently pick one.
- A prior sub-agent once **reinterpreted a reported bug into a different bug** than what the
  reporter actually described. Trust the reporter's framing of *what's wrong*; your job is to
  verify it's real and document it precisely, not to redefine it.
- Files have been accidentally deleted from evidence folders before by an overly-eager cleanup
  step. Never delete anything in service of this workflow unless the user explicitly asks.
