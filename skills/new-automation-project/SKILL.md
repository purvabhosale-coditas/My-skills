---
name: new-automation-project
description: Scaffold a new Java + Playwright + TestNG + ExtentReports UI automation project following the team standard in ~/.claude/CLAUDE.md. Use when starting a brand-new test automation repo from scratch.
---

# New Automation Project

Scaffolds a project matching the conventions in `~/.claude/CLAUDE.md`. The
reference implementation is the `PlaywrightTesting` project
(`~/eclipse-workspace/PlaywrightTesting`) — consult it for concrete examples
of BaseTest, a Page Object, ConfigReader, and the Extent reporting wiring.
Do not copy its project-specific values (URLs, credentials, locators).

## Steps

1. **Confirm inputs with the user**: project name, root package
   (`com.<org>.framework`), and the target application's base URL.

2. **Create the Maven project** with `pom.xml` declaring:
   - `maven.compiler.source`/`target` = 21
   - Dependencies: `com.microsoft.playwright:playwright`, `org.testng:testng`,
     `com.aventstack:extentreports`, `ch.qos.logback:logback-classic` — no
     `test` scope on TestNG if any `src/main/java` class uses TestNG
     annotations (base classes do)
   - Explicitly pin `org.slf4j:slf4j-api` to a 2.x version (matching
     `logback-classic`'s requirement) as its own top-level dependency.
     Playwright transitively pulls `slf4j-api` 1.7.x; without this explicit
     pin, Maven's nearest-wins mediation picks the old one and Logback
     silently no-ops instead of writing logs
   - `maven-surefire-plugin` configured with `<suiteXmlFiles><suiteXmlFile>testng.xml</suiteXmlFile></suiteXmlFiles>`

3. **Create the folder structure**:
   ```
   src/main/java/com/<org>/framework/base/
   src/main/java/com/<org>/framework/config/
   src/main/java/com/<org>/framework/pages/
   src/main/java/com/<org>/framework/utils/
   src/test/java/com/<org>/framework/tests/
   src/test/resources/
   ```

4. **Add `config.properties`** in `src/test/resources/` with `baseUrl`,
   `headless`, and any environment credentials as placeholders — never
   commit real credentials.

5. **Add `ConfigReader`** — a static singleton loading `config.properties`
   from the classpath, exposing `get(String key)`. `get(key)` must check
   `System.getProperty(key)`, then `System.getenv(key)`, before falling back
   to the properties file value, so CI can override any key via `-Dkey=value`
   or an environment variable without touching the committed file. This
   extends `ConfigReader.java` from the reference repo, which does not yet
   implement the override chain.

6. **Add `BaseTest`**, annotated `@Listeners(ExtentTestListener.class)` so
   every subclass inherits reporting registration automatically. Store
   `context`/`page` as `ThreadLocal` fields (with `protected getContext()`/
   `getPage()` accessors) — TestNG reuses one instance of a test class
   across all its `@Test` methods, so plain fields would race if
   `parallel="methods"` is ever enabled in `testng.xml`. Keep `browser`/
   `playwright` as plain `volatile` fields, NOT `ThreadLocal` — they're
   written once in `@BeforeClass` and only read afterward, and
   `@BeforeClass` can run on a different thread than the `@Test` methods
   that follow, so a `ThreadLocal` write there would be invisible to those
   threads. Implement the four-phase lifecycle: `@BeforeClass` launches the
   browser once; `@BeforeMethod` opens a fresh `BrowserContext`+`Page`
   (stored via the ThreadLocals) with video recording enabled and starts
   tracing; `@AfterMethod` stops tracing, and — only on failure — captures a
   screenshot, closes the context to finalize the video, then attaches both
   to the current `ExtentTest` as Base64, finally clearing the ThreadLocals;
   `@AfterClass` closes the browser and Playwright. Model this on
   `BaseTest.java` in the reference repo.

7. **Add `ExtentManager`** (singleton `ExtentReports`/`ExtentSparkReporter`
   writing to `test-output/ExtentReport.html`) and **`ExtentTestListener`**
   (`ITestListener` that only creates the test on `onTestStart` and flushes
   on `onFinish` — no pass/fail logic here, see CLAUDE.md for why). In
   `onTestStart`, create the test with `createTest(name, description)` —
   passing `result.getMethod().getDescription()` alongside the method name —
   so report entries show test intent, not just the method name. This
   listener is registered exactly once, via the `@Listeners` annotation on
   `BaseTest` added in step 6 — do not also add it to `testng.xml` or to
   individual test classes.

8. **Add logging**: create `src/test/resources/logback.xml` with a
   `FileAppender` writing to `logs/automation.log` with
   `<append>false</append>` (fresh log per run, not accumulated) plus a
   console appender. Add a `Log` utility class in `utils/` with a single
   `step(String message)` method that logs via SLF4J and also calls
   `ExtentTestListener.getCurrentTest().info(message)` if a test is active,
   so one call reaches both the log file and the report. Call `Log.step()`
   for user-facing actions and assertions inside page objects and test
   methods (navigate, fill, click, assert) — never log credential/secret
   values, only the action name. For framework lifecycle events in
   `BaseTest` itself (browser launch/teardown, test start/finish), use a
   plain SLF4J logger directly instead of `Log.step()` — see CLAUDE.md's
   Logging section for why (the ExtentTest ThreadLocal isn't valid yet
   during `@BeforeMethod`/`@AfterMethod`).

9. **Add one Page Object per screen** under `pages/`: private final
   `Locator` fields in the constructor, fluent methods returning the next
   page object, zero assertions. Locator priority (most to least preferred):
   `getByRole()` / `getByLabel()` / `getByPlaceholder()` → `getByTestId()`
   (if the app exposes `data-testid`) → `getByText()` → CSS selectors as a
   fallback. Avoid XPath except as a last resort. Add a `Log.step()` call
   before each action, per step 8.

10. **Add the first test class** under `tests/`, named `<Feature>Tests`,
    extending `BaseTest` (the `@Listeners(ExtentTestListener.class)` on
    `BaseTest` already covers this class — do not re-declare it here). Give
    every `@Test` a `groups` (`smoke`/`regression` at minimum) and a
    `description`; add `priority` only for genuinely sequential flows
    paired with `dependsOnMethods`. If a `@DataProvider` supplies "the
    valid credentials" as one of its rows, source them from `ConfigReader`
    inside the provider method rather than duplicating the literal values
    from `config.properties` — otherwise the row silently drifts out of
    sync (and ignores CI's `-D`/env-var override chain) the moment the
    config changes.

11. **Add `testng.xml`** at the project root declaring the suite and test,
    referencing the new test class. Do not add a `<listeners>` block for
    `ExtentTestListener` — it's already registered once via `BaseTest`
    (step 6); declaring it again here would double-register it.

12. **Add a CI workflow** (the reference repo has none — this is a new
    addition, not something to copy). Minimal GitHub Actions job at
    `.github/workflows/tests.yml`:
    - checkout, set up JDK 21
    - cache the Playwright browser directory (`~/.cache/ms-playwright` on
      Linux runners, `%USERPROFILE%\AppData\Local\ms-playwright` on Windows)
      keyed on the `playwright` version pinned in `pom.xml`, so browsers
      aren't re-downloaded every run
    - on cache miss, install browsers with `mvn -q exec:java -Dexec.mainClass=com.microsoft.playwright.CLI -Dexec.args="install --with-deps chromium"`
    - chromium-only is the deliberate default scope, matching local dev; add
      `firefox`/`webkit` to the install args (and to the cache key) only if
      the project needs cross-browser CI coverage
    - run `mvn test`
    - upload `test-output/ExtentReport.html` as a build artifact on every run (pass or fail)

13. **Verify**: run `mvn test` locally, confirm `testng-results.xml` shows
    all tests passing, `test-output/ExtentReport.html` opens with a working
    report showing each test's description and step logs, and
    `logs/automation.log` contains only this run's lines (not prior runs')
    before considering the project ready.
