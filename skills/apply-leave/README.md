# apply-leave

Applies leave end-to-end from a single chat command: `/apply-leave <date range>`
(e.g. `/apply-leave 20th to 25th November`).

## What it does

1. **Checks MCP connections** — confirms Zoho, Google Sheets/Drive, and Gmail are all reachable
   before doing anything else. If any are missing, it tells you which one(s) and waits for you to
   connect them yourself (it never asks for your passwords/tokens).
2. **Works out the dates** — parses the range you typed, infers the year if you didn't give one,
   and excludes weekends (business days only).
3. **Asks for leave type and reason** — every run, no defaults (Casual or Earned, plus a short
   reason).
4. **Files the leave in Zoho People** via the Zoho MCP (`mcp.zoho.in`), matching your leave type
   against the org's real leave type names and confirming the request was actually created.
5. **Updates the Stessa leave tracker sheet** — reads the sheet's header row and appends a new row
   mapped to the matching columns (Name, From/To Date, Leave Type, Reason, Status, Applied On).
6. **Emails the approver (Vaidehi)** at vaidehi.deoghare@coditas.in using a pre-approved mail
   template, no CC.
7. **Sets a Gmail out-of-office auto-reply** for the exact leave window using a pre-approved
   template, replying to all incoming mail.
8. **Reports back** a short summary of what was done, or exactly what failed/was skipped and why.

## Requirements

Three MCP connections, all checked up front (step 0):

| MCP | Used for |
|---|---|
| Zoho (`mcp.zoho.in`) | Filing the leave request in Zoho People |
| Google Sheets/Drive | Reading and updating the Stessa leave tracker sheet |
| Gmail | Sending the approver mail and configuring the out-of-office auto-reply |

Connect any that are missing via `/mcp` or Claude Code's connector/MCP settings before running the
skill (or let the skill tell you which one's missing when you run it).

## Fixed details (baked into the skill, not re-asked each run)

- **Approver**: Vaidehi, vaidehi.deoghare@coditas.in, no CC.
- **Leave tracker sheet**: Stessa —
  https://docs.google.com/spreadsheets/d/1vCePhzBuZJpwnOsADQgNpvXtiMScJG74UEGsZPtnvdo/edit?gid=0#gid=0
- **Applicant**: Purva Bhosale, purva.bhosale@coditas.com.
- **Day counting**: business days only (weekends excluded); company holidays excluded too if Zoho
  exposes a holiday list.
- **Out-of-office scope**: replies to all incoming mail during the leave window, not a filtered
  subset.

## What's asked every time

Only two things, since dates/approver/templates are already fixed:
- **Leave type** (Casual / Earned / other, as you specify)
- **Reason** for the leave

## Mail templates

Stored in `templates/` and used exactly as written (approved once, not re-verified on later runs):

- `templates/approver_mail.md` — the mail sent to Vaidehi requesting approval.
- `templates/ooo_mail.md` — the out-of-office auto-reply used during the leave window.

Placeholders filled in at runtime: `{from_date}`, `{to_date}`, `{leave_type}`, `{num_days}`,
`{reason}`, `{return_date}`.

To change the wording of either mail, edit the template file directly — changes take effect on
the next run without needing re-approval, since editing them is itself the approval.

## Files

```
apply-leave/
├── SKILL.md                     # the skill's step-by-step instructions
├── README.md                    # this file
└── templates/
    ├── approver_mail.md         # mail to Vaidehi
    └── ooo_mail.md               # out-of-office auto-reply
```
