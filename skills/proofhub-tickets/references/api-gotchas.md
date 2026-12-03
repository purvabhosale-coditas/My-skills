# ProofHub v3/Bolt API — confirmed shapes and known traps

This account uses **v3 / Bolt**, not classic v1 — confirmed by `https://api.proofhub.com/v1/...`
404ing, then `https://<companyurl>.proofhub.com/api/v3/...` returning real data. There is no
public documentation for this API; everything below was confirmed by hitting the live endpoint,
not read from a doc.

- **Base URL:** `https://<companyurl>.proofhub.com/api/v3/`
- **Auth header:** `X-API-KEY: <key>`
- **People:** `GET people` → array of `{id, first_name, last_name, email, ...}` — no
  `name`/`username` field.
- **Labels:** `GET labels` — workspace-wide, not per-project. `GET projects/{id}/labels` returns
  `{"code":1302,"message":"Invalid request"}` — that endpoint doesn't exist in v3. A label's
  `projects` array only tracks where it's been used, it doesn't gate where it can be applied.
- **Tasks:** `GET/POST projects/{projectId}/todolists/{listId}/tasks` (no `.json` suffix needed).

## Create vs update — easy to get backwards

- **`POST .../tasks/{id}` does NOT update** — it silently **creates a new task** (ignores the id
  in the URL). Confirmed the hard way; had to delete an accidental duplicate. Never POST with an
  id in the path expecting an update.
- **`PUT .../tasks/{id}` DOES update**, one field at a time is safest:
  - `{"stage": <stageId>}` (not `stage_id`) — moves workflow stage, response has
    `"stage_change": true`.
  - `{"description": "<raw html>"}` — updates only the description.
  - `{"title": "<new title>"}` — updates only the title.
  - `{"labels": [...]}` — confirmed working the same way.
  - A PUT with an unrelated/no-op field (e.g. trying to find a "move list" field) still returns
    200 and can silently **re-normalize the stored description's HTML** (e.g. `<b>`/`<ol>` →
    `<div>/<strong>`, paragraph wrapping changes) even though the content is unchanged — harmless
    to the text itself, but don't be alarmed by the diff, and don't keep firing speculative PUTs
    at a real ticket just to probe field names once you've seen this happen.

## Comments

- `GET .../tasks/{id}/comments` lists comments (empty array if none).
- `POST .../tasks/{id}/comments` creates one, but **the text field is `description`**, same name
  as on tasks — **not `comment`**. Posting `{"comment": "..."}` silently creates a comment with
  an *empty* body (no error, `comments_count` still increments). Always use `description`, and
  verify a just-created comment's returned `description` isn't empty before assuming success.
- `PUT .../tasks/{id}/comments/{commentId}` with `{"description": "..."}` updates an existing
  comment's text.

## Description double-escaping — don't round-trip a GET

`GET` returns `description` **HTML-entity-escaped** (e.g. `&lt;b&gt;...&lt;/b&gt;`) — that's
literally what's stored; ProofHub's UI un-escapes it once when rendering. If you build an
"append to existing description" PUT by taking the GET'd value and concatenating raw HTML onto
it, the **old part gets double-escaped** and renders as literal `<b>`/`<br>` text in the UI.
**Rule: never reuse a GET'd `description` as the base for a PUT.** Always rebuild the full
description fresh from the source row (sheet or drafted content), including whatever you're
appending, and PUT that.

## Workflow stages are per-list, not fixed per project

Different todolists in the same project can use different workflows. To find a stage id:
`GET /api/v3/projects/{projectId}/todolists/{listId}/tasks/{anyTaskId}` → read `.workflow.id`,
then `GET /api/v3/workflows/{workflowId}` → `.workflow_stages[]`. Don't assume a stage name
exists in a workflow without checking.

## File/multipart uploads are blocked

Every multipart/file `POST` — including to a deliberately nonexistent path — returns
`{"code":1201,"message":"INCOMPLETE HEADERS"}`, while a JSON POST to that same nonexistent path
returns the normal `{"code":1003,"message":"Permissions denied"}`. This means the API key's
multipart requests are rejected by some header/auth check *before* routing even happens — likely
a session-cookie/CSRF requirement only the browser UI satisfies. Several plausible endpoints were
tried (`.../tasks/{id}/attachments`, `api/v3/attachments`, `api/v3/files`, `api/v3/upload`,
`api/v3/projects/{id}/attachments`) — all hit the same wall, so it isn't a wrong-path problem.

**Workaround:** link the sheet's Drive URL(s) into the description text instead of a true
attachment (see SKILL.md step 4). If attachments genuinely require a logged-in browser session,
this may not be automatable via the public API key at all.

## No working "move task to another list" shape found

Tried extensively against a real ticket: `PUT`/`PATCH` on the task with `list`, `list_id`,
`todolist_id`, `new_list_id`, `to_todolist_id`, `destination_todolist_id`, and a nested
`{"list": {"id": ...}}` — all returned 200 but left the task's list unchanged (silently ignored).
A dedicated `POST .../tasks/{id}/move` endpoint exists (confirmed via `OPTIONS` listing it, and
it returns `{"code":1302,"message":"Invalid request"}` instead of 404 for any body tried) but no
field name tried satisfies it: `todolist_id`, `list`, `list_id`, `new_todolist_id`,
`to_todolist_id`, `destination_todolist_id`, `new_todolist`, `destination_list_id`,
`move_to_todolist_id`, `project_id`+`todolist_id` together, nested `{"todolist":{"id":...}}`,
`{"id": ...}`. No public v3 docs exist to check against (web search only surfaces ProofHub's
end-user help docs describing a manual "copy/move task" UI feature, confirming the capability
exists in the product — just not confirmed reachable via this API key, or not found yet).

**Before trying again:** this needs either the correct payload shape (not yet found — try a
company support ticket for the real v3 "move" contract) or doing it through the web UI /
browser automation instead of the REST API. The practical workaround used so far: create a new
ticket in the target list with the same content and stage, then delete the original manually in
the UI.

## `alltodo?assigned=` is not a reliable assignee filter

Confirmed 2026-10-29 on the L&D One View project: the response includes tasks whose `assigned`
array is empty. Always re-filter client-side on `assigned` (items may be ids or `{id}` objects).
`alltodo` returns task-shaped entries here (with `stage`, `labels`, `list`, `project`).
