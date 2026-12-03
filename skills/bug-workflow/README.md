# bug-workflow

Turns a short, informal bug description into a fully documented defect: a detailed row in
`OneView_BugSheet.xlsx`, confirmed with you in chat, then a matching ProofHub ticket.

A one-liner like "bucket name should be max 30 characters" isn't enough to act on. This skill
turns it into exact repro steps, expected vs. actual behaviour, severity and module, grounded in
what the product is supposed to do (spec, flows, designs, repo), not in guesses.

## Files

| File | Purpose |
|------|---------|
| `SKILL.md` | The skill instructions Claude follows (trigger description, workflow, ProofHub format) |
| `scripts/append_bug_row.js` | Adds one new row to the unzipped bug sheet (`sheet1.xml` + `sharedStrings.xml`) without regenerating the file |
| `README.md` | This file |

## When to use it

- You give a short bug description and want it properly documented.
- You say things like "log this as a bug and raise a ticket" or "file this properly".

For evidence already sitting in the `Bugs` folder with no spec check needed, use the lighter
`bug-logging` skill instead.

## How it works

**Setup (once per session).** Claude asks, one question at a time, for the requirement docs/flows/
designs, repo access (optional) and the live bug sheet path. ProofHub access is always available.

**Per-bug loop**

1. **Take the short description.**
2. **Check it against the spec.** Claude compares actual vs. expected behaviour. If the spec says
   the behaviour is correct, it asks you before logging anything. It also quietly checks whether a
   test case already exists (automation and test case workbooks).
3. **Write the sheet row.** It adds steps, expected, actual, severity, module and the next free
   `DEF_NN`. The xlsx is edited safely (unzip, edit XML, rezip, validate, back up, copy over),
   never regenerated, so existing hyperlinks and comments survive.
4. **Ask about the Drive link** for the evidence (upload it for you, you send a link, or none for now).
5. **Show the row and wait for your confirmation.**
6. **Create the ProofHub ticket** in the "Bugs for Module 1" list.
7. **Show the finished bug** with every detail that was logged (ticket link, title, steps, labels,
   assignees, attachments, sheet-only fields) so you can request changes.
8. **Test-coverage question.** If no test case exists, Claude asks whether to add one to the test
   case sheet and the automation suite.

## Example

Evidence: `Bugs/Bucket name should be max 30 characters.PNG` (Bucket Catalogue page).

| Step | What happens |
|------|--------------|
| Your input | "Bucket name should be max 30 characters" |
| Spec check | Does the Add Bucket form accept names over 30 characters? Does the spec set a limit? |
| Sheet row | Title: "Bucket name accepts more than 30 characters". Steps: Catalogue → Bucket → Add Bucket → enter a 31+ character name → Save. Expected: validation error or a 30-character limit. Actual: the long name is saved. Module: Catalogue. Next `DEF_NN`. |
| Confirmation | Claude pastes the key fields and asks "Create the ProofHub ticket?" |
| Ticket | Title without a DEF prefix, description in the fixed template, labels and assignees resolved from ProofHub |
| Final review | Full details printed back, then the test-coverage question |

(Field values above are illustrative; the real ones come from the spec check.)

## Safety rules

- The bug sheet is never rewritten wholesale. It is edited in place, validated, and backed up first.
- No ProofHub ticket is created until you explicitly confirm.
- Claude pushes back if the evidence doesn't support the report being a bug, but never reinterprets
  what you said the bug is.
- Nothing in the evidence folders is deleted unless you ask.
- Ticket updates use `PUT` only. `POST` on an existing ticket creates a duplicate.
- If two copies of the bug sheet disagree, Claude stops and asks which is authoritative.
