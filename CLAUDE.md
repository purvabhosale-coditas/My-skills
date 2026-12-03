# Test Automation Standard

## Stack
- Java 21, Maven
- Playwright (Java) for browser automation
- TestNG for test execution
- ExtentReports (Spark reporter) for HTML reporting
- SLF4J + Logback for file logging

## Folder structure
src/main/java/com/<org>/framework/
  base/     BaseTest — browser & context lifecycle
  config/   ConfigReader — properties loader
  pages/    Page Object classes
  utils/    ExtentManager, ExtentTestListener, ScreenshotUtil
src/test/java/com/<org>/framework/tests/   Test classes
src/test/resources/config.properties       Environment config
testng.xml                                  Suite definition (wired via Surefire)

This standard assumes the framework code (base/config/pages/utils) may eventually be extracted into a shared library consumed by multiple test repos — that's why it lives under `src/main/java`, separate from the `src/test/java` scenarios that consume it. For a one-off standalone project with no reuse across repos, moving everything under `src/test/java` is simpler and removes the need to keep TestNG un-scoped in `pom.xml` below.

## Naming
- Test class: `<Feature>Tests` (e.g. LoginTests)
- Page object: `<Feature>Page` (e.g. LoginPage, DashboardPage)
- Test method: `<action>Should<Outcome>` (e.g. validLoginShouldSucceed)
- DataProvider: `<domain>Data`, referenced by name in `@Test(dataProvider=...)`

## Page Object Model rules
- One class per page/screen; locators as `private final Locator` fields set in the constructor
- Fluent navigation: action methods return the next page object (or `this`)
- No assertions inside page objects — assertions belong only in test classes
- Locator priority (most to least preferred): `getByRole()` / `getByLabel()` / `getByPlaceholder()` → `getByTestId()` (if the app exposes `data-testid`) → `getByText()` → CSS selectors as a fallback. Avoid XPath except as a last resort

## Test lifecycle & independence
- `@BeforeClass`: launch browser once per class
- `@BeforeMethod`: new BrowserContext + Page per test — full isolation, no shared state
- `@AfterMethod`: close context; on failure only, capture screenshot + video + trace
- `@AfterClass`: close browser + Playwright
- Every test must pass standalone and in any run order — no inter-test dependencies
- `context`/`page` fields in `BaseTest` are `ThreadLocal`, not plain instance fields — TestNG reuses one instance of a test class across all its `@Test` methods, so plain fields would race if `parallel="methods"` is ever enabled in `testng.xml`. `browser`/`playwright` stay plain `volatile` fields (written once in `@BeforeClass`, read-only afterward) — they must NOT be `ThreadLocal`, since `@BeforeClass` can run on a different thread than the `@Test` methods that follow under `parallel="methods"`, and a `ThreadLocal` write on one thread is invisible to another

## Tagging
- `@Test` always declares `groups` and `description`
- `priority` is optional — set it only for genuinely sequential flows (paired with `dependsOnMethods`); independent tests must not rely on priority ordering
- Groups: `smoke` (critical happy path), `regression` (full coverage), plus feature-specific groups as needed
- Disabled/demo tests: `enabled = false` with a description explaining why

## Reporting
- `ExtentManager`: singleton providing one ExtentReports/Spark instance for the whole run
- `@Listeners(ExtentTestListener.class)` is declared once, on `BaseTest` — every test class inherits it automatically; do not re-declare it per test class or in `testng.xml`, or it risks double registration
- `ExtentTestListener` (ITestListener): only creates the ExtentTest (`onTestStart`) and flushes (`onFinish`)
- `onTestStart` creates the ExtentTest with both the method name and its `@Test` description (`createTest(name, description)`) — report entries must show test intent, not just the method name
- Pass/fail/skip status and attachments are recorded in `@AfterMethod`, not the listener — listener callbacks fire *before* `@AfterMethod`, so failure artifacts don't exist yet at that point
- Screenshots/videos attached as Base64 (not file paths), so the report is self-contained and shareable
- Discard passing-test artifacts to keep output small; keep everything on failure

## Logging
- SLF4J + Logback (`logback-classic`) write structured logs to `logs/automation.log`
- Pin `org.slf4j:slf4j-api` to an explicit 2.x version in `pom.xml` — Playwright transitively pulls `slf4j-api` 1.7.x, and without pinning, Maven's nearest-wins dependency mediation picks the old one, which makes Logback silently fall back to a no-op logger (no error, logs just never appear)
- `logback.xml` (in `src/test/resources`) uses a `FileAppender` with `<append>false</append>` on `logs/automation.log`, so every run starts the file fresh instead of accumulating across runs
- A single `Log.step(message)` utility (in `utils`) logs to both SLF4J and the current `ExtentTest` in one call, so page objects and tests only need one line per action to land in both the log file and the report
- Log user-facing actions and assertions (navigate, fill, click, assert) at INFO — never log credential/secret values; log the action only (e.g. "Filling password", not the password itself)
- Framework lifecycle events (browser launch/teardown, test start/finish in `BaseTest`) log via a plain SLF4J logger directly, not through `Log.step()` — the listener's ThreadLocal `ExtentTest` isn't valid yet during `@BeforeMethod`/`@AfterMethod` (it's set in `onTestStart`, which fires *after* `@BeforeMethod`), so routing framework-level messages through `Log.step()` there would misattribute them to the previous test's report entry

## Config
- All environment-specific values (URLs, credentials, headless flag) live in `config.properties`, read via one `ConfigReader` — never hardcode in tests or pages
- `ConfigReader.get(key)` must check a `-D` system property, then an environment variable matching `key`, before falling back to the `config.properties` value — this is how CI injects real secrets without committing them

## Definition of done for a new test
- Uses Page Object Model — no raw locators in the test class
- Declared in a group, has a description
- Passes both alone and as part of the full suite
- Leaves no shared browser/page state after teardown

# Bug log format — how evidence is attached
- Evidence is embedded in the workbook itself, not linked from Google Drive. Do not upload screenshots/recordings to Drive or paste Drive links in an Attachments column.
- The bug sheet has a separate **Evidence** tab. Each bug gets its own heading on that tab (heading text = the bug's S No + title/observation), with that bug's screenshots embedded as images directly beneath it, in step order.
- In the main bug-log row, the **Evidence** column holds only the short label "Evidence" as a link to that bug's heading on the Evidence tab — no URLs to external storage.
- Keep evidence per bug together under its own heading; never mix screenshots of different bugs, and keep heading names identical to the row's title so the link target is unambiguous.
- Reference format: the EY report workbook (`controltower-uat.sailife.com_EY report.xlsx`) — columns S No, Observation, Severity, Status, QA Remark, Description, Risk, Recommendation, Affected Assets, Evidence, Comments.
- In the `bug-workflow` skill this sits alongside the Drive-link way (not instead of it): always ask the user, with multiple-choice options, which way to use per bug — embed, Drive link, both, or none.
- For ProofHub tickets, attach embedded screenshots to the ticket directly.
- Embedding images in the workbook is an edit to the file — follow the Drive/Sheets and CLI approval rules before doing it.

# Google Drive / Sheets safety
- Never take any action on Google Drive (or Sheets/Docs in Drive) on your own — no creating, uploading, copying, moving, renaming, editing cells, inserting rows, deleting or sharing — without asking the user first and getting a clear yes for that specific action.
- Reading and searching are fine; every write needs prior approval. Say what you will change (file, tab, range/rows) before doing it.
- Approval applies to that action only; it does not carry over to later changes, other files, or other sessions.

# Command-line changes need approval
- Never make a change through the CLI (shell, PowerShell, git, gh, package managers, installers, scripts) without asking the user first and getting a clear yes for that specific action. This covers installing or uninstalling software, editing system or user config, creating/moving/deleting files, git commits/pushes/branch changes/stashes, opening PRs, and anything else that alters state on the machine or a remote.
- The GitHub CLI (`gh`) is covered explicitly: never run `gh pr create/merge/close/edit/comment/review`, `gh issue create/edit/close/comment`, `gh release`, `gh repo` changes, `gh auth login/logout/refresh`, `gh api` with POST/PUT/PATCH/DELETE, or any other `gh` command that creates, changes or deletes something on GitHub, without asking first. Read-only `gh` (`pr view/list/status/checks/diff`, `issue view/list`, `auth status`, `--version`) is fine.
- Read-only commands (listing, reading, searching, status, diff, log, version checks) are fine without asking.
- Say what you will run and what it will change before running it.
- Approval applies to that action only; it does not carry over to later changes, retries with different commands, or other sessions.

# No sub-agents
- Never use sub-agents, forks or any other delegated agents (the Agent tool, `fork`, Workflow, background agents) for any task, in any project. Do all the work directly in the main session.
- This holds even for large or parallelisable work. If something is big, do it step by step yourself, or say it is big and ask how to proceed — do not spawn agents.
- Only use a sub-agent if the user asks for one explicitly in that message; that approval covers that one request only.
