---
name: test-case-generation
description: Generate structured test cases from requirements, user stories, FRDs, flows, designs, or a live page, in the team's TC ID / Objective / Preconditions / Steps / Expected / Actual / Status / Attachments workbook format. Use when the user asks to write, generate, or create test cases, test scenarios, or test coverage for a feature, screen, API, or ticket.
---

# Test Case Generation

## 1. Gather input
Identify the source of truth, in this order: files/links the user gave (requirements, user stories, Figma, flows), the repo/code, then the live app. If the feature scope is unclear, ask **one** concise question (module/screen, roles, environment) — otherwise proceed and state assumptions.

Never invent business rules. If the source is silent on behaviour, list it under **Open Questions** instead of guessing an expected result.

## 2. Analyse before writing
Extract: actors/roles, preconditions, inputs and their constraints (type, length, required, format), business rules, state transitions, integrations, error messages, permissions.

## 3. Coverage checklist (apply every category that is relevant)
- **Functional / positive**: main flow, alternate flows
- **Negative**: invalid, missing, malformed input; unauthorised access; wrong state
- **Validation**: required fields, formats, error message text, inline vs. submit-time
- **Boundary**: min/max/min-1/max+1, empty, whitespace, special chars, long text, unicode
- **Equivalence partitions**: one case per class, not per value
- **State / workflow**: transitions, back/refresh, repeat submit, session expiry
- **Roles & permissions**: each role vs. allowed/forbidden actions
- **Data**: create/edit/delete/duplicate, persistence after reload
- **UI/UX**: labels, placeholders, enabled/disabled states, responsive, keyboard/tab order
- **Integration / API**: status codes, payload, downstream effects
- **Non-functional (only if asked or clearly relevant)**: performance, security basics, accessibility, compatibility

Keep cases atomic (one verification objective each) and independent (no reliance on another case's result), consistent with the automation standard.

## 4. Case format (team standard — matches existing Stessa/OneView workbooks)
One sheet per module/flow, with exactly these columns:

| TC ID | Test Case Objective | Preconditions | Test Steps | Expected Result | Actual Result | Status | Attachments |
|---|---|---|---|---|---|---|---|

- **TC ID**: `TC_<MODULE>_<NNN>` with a short upper-case module code and zero-padded number (e.g. `TC_EMP_001`, `TC_DMA_003`, `TC_ENH_014`). Reuse the module code if the workbook already has one; numbering is sequential per sheet.
- **Test Case Objective**: starts with "Verify ..." — one line, intent-first. A scenario prefix is fine when the source has scenarios (e.g. `[Scenario 3] Verify ...`).
- **Preconditions**: role + state, terse (e.g. "Employee is logged in", "IT Admin logged in; Partner-routed ticket; DM approval not yet requested").
- **Test Steps**: numbered `1. ... 
2. ...` in one cell, user-level actions, UI labels in single quotes.
- **Expected Result**: specific and observable, with exact toast/message/title text in single quotes when the source gives it.
- **Actual Result / Status / Attachments**: leave empty on generation; Status = `Not Executed`. Valid statuses: Pass, Fail, Blocked, Not Executed. On execution, Actual Result is `PASS - ...` / `FAIL - ...` / "As expected", and Attachments holds the evidence link or Bugs folder path.
- **Traceability** (when the source has FR/BR/story IDs): put them in an extra trailing `Comments` column, e.g. `FR-1.2, BR-1
Stories: BE-01.1`.

Priority/group (smoke vs regression) is NOT a column. Keep smoke/regression as a separate `Regression suite` sheet listing TC IDs, as in the Flow-wise workbook, and tag via TestNG groups only at automation time.

No real credentials in steps — use placeholders.

## 5. Output
1. Short **Assumptions / Open Questions** list.
2. Coverage summary (counts by module and by type: positive/negative/boundary/validation/UI/edge).
3. The cases as a markdown table in chat. If more than ~25 cases, write the workbook instead and show the summary plus a sample.
4. Workbook (`.xlsx`, via the `xlsx` skill), saved where the user specifies, else the current project folder, named `<Project>_<Feature>_Test_Cases.xlsx`:
   - `Summary` sheet first: columns Module | Test Cases Count | Pass | Fail | Blocked | Not Executed, using live formulas (`=COUNTA('Sheet'!A2:A<n>)`, `=COUNTIF('Sheet'!G2:G<n>,"Pass")`, ...), plus a Total row.
   - One sheet per module/flow with the 8 columns above, header row frozen, text wrapped.
   - Optional traceability sheets (Story / FRD) when the source has IDs.
If an existing workbook for the project is present, append to it in its own style rather than creating a new one.

## 6. Automation hand-off (only when asked)
Map each TC ID to `<action>Should<Outcome>` method names and `<Feature>Tests` classes per ~/.claude/CLAUDE.md, with `@Test(groups=..., description=<Test Case Objective>)`. Do not generate automation code unless requested.

## Quality bar
- No duplicates or near-duplicates; merge cases that differ only by data into one case with a data table.
- Every requirement/acceptance criterion maps to at least one case — state any that don't.
- Negative and boundary cases outnumber nothing by default but must exist for every input field.
