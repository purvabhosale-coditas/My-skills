---
name: apply-leave
description: Apply leave end-to-end - connects to Zoho MCP (mcp.zoho.in) to file the leave request, updates the Stessa leave tracker Google Sheet, emails the approver (Vaidehi) using an approved template, and configures a Gmail out-of-office auto-reply for the leave dates using an approved template. Use when the user types "/apply-leave" followed by a date range (e.g. "/apply-leave 20th to 25th November").
---

# Apply leave — Zoho People + Stessa tracker + approver mail + OOO

Triggered by `/apply-leave <date range>` (e.g. `/apply-leave 20th to 25th November`). Runs these
steps in order: check the required MCP connections, work out the dates, ask leave type/reason,
file the leave in Zoho People, update the Stessa tracker sheet, email the approver, then set the
Gmail out-of-office auto-reply. Stop and tell the user plainly if any step's required tool isn't
available or a step fails — never fake success or silently skip a step.

## 0. Check required MCP connections first

Before doing anything else, confirm all three are actually reachable (ToolSearch for their tool
names, e.g. "zoho", "sheets"/"drive", "gmail"; a deferred-but-listed tool counts as available):

- **Zoho MCP** (`mcp.zoho.in`) — needed for step 3 (file the leave in Zoho People).
- **Google Sheets/Drive MCP** — needed for step 4 (update the Stessa tracker sheet).
- **Gmail MCP** — needed for steps 5-6 (approver mail and out-of-office).

For any that aren't connected: tell the user plainly which one(s) are missing and that they need
to connect it themselves via `/mcp` or Claude Code's connector/MCP settings — never ask them to
paste a password, API token, or OAuth code into chat for you to hold or use yourself. Wait for
them to confirm it's connected, then re-check before continuing. Don't start step 1 until all
three are confirmed reachable — fail fast rather than getting partway through and stalling.

## 1. Work out the dates

- Parse the start and end date from the command text, whatever format the user typed ("20th to
  25th November", "28 Nov - 2 Dec", etc.).
- No year given → use the next upcoming occurrence of that date relative to today (IST). If the
  month/day is today or later this year, use this year; if it has already passed this year, use
  next year.
- Leave is business days only (Mon-Fri) — drop any Saturday/Sunday inside the range both when
  counting days and when listing the dates to apply for. If the Zoho MCP exposes a company
  holiday list, exclude those too; otherwise weekends are the only exclusion.
- `num_days` = count of business days in the range.
- `from_date` / `to_date` = first/last business day in the range, formatted like "20 Nov 2026".
- `return_date` = the next business day after `to_date`.

## 2. Ask for leave type and reason — every time

Always ask in chat (don't default or guess):
- Leave type: Casual or Earned (the two types in use here — if the user names a different type,
  use what they say).
- Reason: a short free-text reason for the leave.

## 3. File the leave in Zoho People

- Zoho People is reached through the Zoho MCP server (`mcp.zoho.in`), confirmed reachable in
  step 0. Look up the employee's own available leave types from Zoho and match
  `leave_type` from step 2 against the org's real leave type names/IDs — don't hardcode an ID.
- File a leave request for `from_date` through `to_date` with the reason from step 2, for the
  employee identified by purva.bhosale@coditas.com.
- Confirm the request was actually created (read back the created record / request id) before
  moving on. If Zoho rejects it (e.g. insufficient leave balance), stop here and report that to
  the user instead of continuing to the next steps.

## 4. Update the Stessa leave tracker sheet

Sheet: https://docs.google.com/spreadsheets/d/1vCePhzBuZJpwnOsADQgNpvXtiMScJG74UEGsZPtnvdo/edit?gid=0#gid=0

- Load the `google-workspace` skill's guidance before any Sheets call, if it hasn't been loaded
  this session.
- Read the header row of the `gid=0` sheet first — don't assume fixed column positions. Map these
  values to whichever columns match by name (case-insensitively, allowing reasonable synonyms):
  Name → "Purva Bhosale", From Date → `from_date`, To Date → `to_date`, Leave Type → `leave_type`,
  Reason → reason from step 2, Status → "Applied" (or "Pending Approval"), Applied On → today's
  date.
- Append a new row — don't overwrite existing rows. If one of these fields clearly has no
  matching column, leave that cell blank rather than guessing; if several don't match, say so and
  ask the user once instead of inventing a column.

## 5. Email the approver (Vaidehi)

- Recipient: vaidehi.deoghare@coditas.in. No CC.
- Use the template at `templates/approver_mail.md` in this skill folder exactly as written — it
  was already approved by the user and should not be re-verified on each run. Fill in
  `{from_date}`, `{to_date}`, `{leave_type}`, `{num_days}`, `{reason}` from steps 1-2.
- Send via the Gmail MCP from purva.bhosale@coditas.com.

## 6. Configure the out-of-office auto-reply

- Use the template at `templates/ooo_mail.md` in this skill folder exactly as written (also
  pre-approved) — fill in `{from_date}`, `{to_date}`, `{return_date}`.
- Set the Gmail vacation responder/auto-reply for the exact leave window (`from_date` 00:00 to
  `to_date` 23:59, IST), with it replying to all incoming mail (not restricted to contacts only)
  — the user confirmed they want it to cover anything received during the leave, not a filtered
  subset.
- Confirm the responder is actually enabled (read back its state) before finishing.

## 7. Report back

Give one short summary: leave filed (dates, type, Zoho request id/status), tracker row added,
mail sent to Vaidehi, and the OOO window configured. If any step was skipped or failed, say
exactly which one and why — don't imply success for a step that didn't complete.
