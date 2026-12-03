# ProofHub credentials and project config

Global, account-wide reference — not tied to any one project folder. Any Claude Code session
can read this file directly, and `PROOFHUB_API_KEY` / `PROOFHUB_BASE_URL` are also available as
environment variables in every session already (set in `~/.claude/settings.json`), so you don't
need to ask the user for them or re-derive them from here — just use `$PROOFHUB_API_KEY` /
`$PROOFHUB_BASE_URL` directly. This file exists as a durable, human-readable backup/reference of
the same values, plus the project and list IDs that aren't env vars.

## Credentials

- `PROOFHUB_API_KEY = <set-in-env>`
- `PROOFHUB_BASE_URL = https://coditas.proofhub.com/api/v3`
- Auth header: `X-API-KEY: <key>` (not `Authorization: Bearer ...`)

These are also set globally in `~/.claude/settings.json` under `"env"`, so every new Claude Code
session on this machine inherits them automatically — confirmed working via a fresh session's
live `GET /me` call returning HTTP 200.

## Project and list IDs

### OneView
`PROOFHUB_PROJECT_ID = 9634661254` ("L&D One View")

| List | ID |
|---|---|
| Bugs for Module 1 | 271564294134 |
| Bugs for MCP Testing | 271688854931 |
| Bugs for Training Program | 271722464636 |
| Training Program (enhancements) | 271681663512 |
| Module 1 - Skill Mapping and evaluation | 271554036186 |

### Stessa
`PROOFHUB_PROJECT_ID = 9494347179`

| List | ID | Notes |
|---|---|---|
| Stessa - Phase 1 | 270617265720 | Workflow "Basic workflow" id 2888635729; stages To do / In Progress / On UAT / Ready for prod / Done — **no "Ready for retest" stage exists in Stessa** |
| Stessa - Phase 2 | 271733387451 | Was empty through 2026-10-21; has 40 feature/story tickets as of 2026-10-28 (titles prefixed `[Frontend]`/`[Backend]` as plain text, not ProofHub labels) |
| Inter App communication | 271459787896 | |

### Labels (Stessa workspace)
- Bug = 6938706981
- FE bug = 7559258560
- **BE Bug** (capital B — not "BE bug") = 7559272129

### People
- Purva Bhosale (the user) = 14597228542 (Purva Gujar = 14311172907 is a different person)

### Labels (OneView workspace, Training Program list)
- Medium = 6138709155
- Low = 7874269831
- Backend = 8676343670
- **On Hold = 7268847368** — tickets with this label are never listed as the user's work (see SKILL.md §10)

## Rules for using this file

1. **Env vars first.** Never hardcode the key/URL in a one-off script if `$PROOFHUB_API_KEY` /
   `$PROOFHUB_BASE_URL` are available in the shell — read them from the environment so a leaked
   script doesn't leak the credential too.
2. **This file can go stale.** Project/list/label IDs shift as workspaces get restructured
   (see `api-gotchas.md` for examples). Before trusting an ID here for a destructive or
   high-stakes write, do a quick `GET` to confirm it still resolves to the expected name.
3. **Don't expand this file into a general secrets store.** It's scoped to ProofHub only. Other
   services' credentials belong in their own reference, not bolted on here.
4. Full field-mapping, HTML template, and API gotchas live in `SKILL.md` and
   `references/api-gotchas.md` — this file is IDs/credentials only, not workflow rules.
