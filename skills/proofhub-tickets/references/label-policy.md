# Label policy by project

Labels always resolve against the workspace-wide `GET /labels` list (see
`api-gotchas.md`). This file tracks which *convention* each project's sheets actually follow —
i.e. what should end up in the `labels` array for a ticket — since it differs per project and
has changed over time for at least one of them.

## Stessa board (project "Stessa", id confirmed in `plan.md` at project setup)

Use the sheet's `Labels` column exactly as written, split on commas. Typical values seen:
`Bug, FE bug`, `Bug, BE bug, FE bug`. No severity label convention here — don't apply the
OneView rule below to Stessa sheets.

## OneView / "L&D One View" project

**Before 2026-10-08:** sheet's `Labels` column used as-is, same as Stessa (e.g.
`Bug, Frontend, High` or `Bug, Backend, Medium`).

**From 2026-10-08 onward (explicit user policy change):** drop the generic `Bug` label
entirely; add the row's own `Severity` value (Low/Medium/High) as a label instead, keeping any
area label (Frontend/Backend) that was already there. So a sheet row with
`Labels: Bug, Backend` and `Severity: Medium` becomes `[Backend, Medium]`, not
`[Bug, Backend]` and not `[Bug, Backend, Medium]`.

Rationale given: OneView wants tickets labeled by how urgent/impactful they are (severity),
not by the generic fact that they're a bug — every ticket in a "Bugs for ..." list is already
known to be a bug, so the label carries no new information; severity does.

When scripting this (e.g. the existing Java tool's `Main.withSeverityLabelNoBug`), make it an
explicit per-run flag rather than hardcoding it as the only behavior — other projects (Stessa)
still use the plain "Bug" convention, and a future OneView policy change should be just as easy
to opt into/out of.

## New project with no established convention

Don't assume either pattern. Show the sheet's raw `Labels` column in the dry-run output and ask
the user once which convention to use, then remember it for the rest of that session.
