"""
Shared pytest fixtures for the TutorialsNinja Playwright project.

This project intentionally uses Playwright's synchronous API.
Do not mix these fixtures with async def tests or async_playwright().
"""
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

try:
    import allure
except ImportError:  # Allure is optional; tests still run without it.
    allure = None


ROOT_DIR = Path(__file__).resolve().parent
REPORTS_DIR = ROOT_DIR / "reports"
SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"
TRACES_DIR = REPORTS_DIR / "traces"
VIDEOS_DIR = REPORTS_DIR / "videos"


def _as_bool(value, default=False):
    """Convert pytest/plugin/INI values to a reliable boolean."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (list, tuple)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "on", "headed"}


def _as_string(value, default=""):
    """Normalize values returned by pytest-playwright (some are lists)."""
    if value is None:
        return default
    if isinstance(value, (list, tuple)):
        return str(value[0]) if value else default
    return str(value)


def get_config_value(config, option_name, default=None):
    """
    Read an option safely from pytest command line first, then pytest.ini.
    pytest-playwright exposes --browser as a list, so callers normalize it.
    """
    try:
        value = config.getoption(option_name)
    except (ValueError, AttributeError):
        value = None

    if value is not None:
        return value

    # pytest.ini values are registered by pytest-playwright for these options.
    try:
        value = config.getini(option_name)
    except (ValueError, AttributeError):
        value = None

    return default if value is None else value


def pytest_configure(config):
    """Create artifact folders before the first test starts."""
    for folder in (REPORTS_DIR, SCREENSHOTS_DIR, TRACES_DIR, VIDEOS_DIR):
        folder.mkdir(parents=True, exist_ok=True)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Expose setup/call/teardown reports to fixtures."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


def _test_failed(request):
    """Return True when setup or test execution failed."""
    return any(
        getattr(request.node, f"rep_{phase}", None) is not None
        and getattr(request.node, f"rep_{phase}").failed
        for phase in ("setup", "call")
    )


def _allure_attach_file(path, name, attachment_type):
    """Attach an artifact only when Allure is installed and the file exists."""
    if allure is not None and path and Path(path).is_file():
        allure.attach.file(str(path), name=name, attachment_type=attachment_type)


@pytest.fixture(scope="function")
def browser_context(request):
    """
    Start one browser/context per test and always close every resource.

    Supports chromium, firefox and webkit. The installed pytest-playwright
    plugin may return --browser as ['chromium']; this fixture handles that.
    """
    browser_name = _as_string(
        get_config_value(request.config, "browser", "chromium"), "chromium"
    ).strip().lower()

    headed = _as_bool(get_config_value(request.config, "headed", False))
    video_option = _as_string(
        get_config_value(request.config, "video", "off"), "off"
    ).strip().lower()

    if video_option not in {"on", "retain-on-failure", "off"}:
        video_option = "off"

    print(f"[OK] Starting browser: {browser_name}")
    print(f"[OK] Headless mode: {not headed} (headed={headed})")

    with sync_playwright() as playwright:
        browser_type = {
            "chromium": playwright.chromium,
            "firefox": playwright.firefox,
            "webkit": playwright.webkit,
        }.get(browser_name)

        if browser_type is None:
            raise ValueError(
                f"Unsupported browser '{browser_name}'. "
                "Choose chromium, firefox or webkit."
            )

        browser = browser_type.launch(headless=not headed)
        context = None
        video_paths = []

        try:
            context_options = {}
            if video_option in {"on", "retain-on-failure"}:
                context_options["record_video_dir"] = str(VIDEOS_DIR)

            context = browser.new_context(**context_options)
            yield context

        finally:
            print("[CLEANUP] Closing browser context...")
            try:
                if context is not None:
                    # Capture page video handles before closing; files finalize on close.
                    for page in context.pages:
                        try:
                            if page.video:
                                video_paths.append(page.video.path())
                        except Exception:
                            pass
                    context.close()
            finally:
                # Always close the browser, even if context creation/cleanup fails.
                browser.close()

            # Video files are complete only after context.close().
            if video_option == "on" or (
                video_option == "retain-on-failure" and _test_failed(request)
            ):
                if allure is not None:
                    for index, video_path in enumerate(video_paths, start=1):
                        try:
                            _allure_attach_file(
                                video_path,
                                f"{request.node.name}_video_{index}",
                                allure.attachment_type.WEBM,
                            )
                        except Exception as exc:
                            print(f"[WARN] Could not attach video: {exc}")


@pytest.fixture(scope="function")
def page(request, browser_context):
    """
    Create a page, navigate to the configured base URL and collect artifacts.
    """
    base_url = _as_string(
        get_config_value(
            request.config, "base_url", "https://tutorialsninja.com/demo/"
        ),
        "https://tutorialsninja.com/demo/",
    )
    screenshot_option = _as_string(
        get_config_value(request.config, "screenshot", "only-on-failure"),
        "only-on-failure",
    ).strip().lower()
    tracing_option = _as_string(
        get_config_value(request.config, "tracing", "off"), "off"
    ).strip().lower()

    if screenshot_option not in {"on", "only-on-failure", "off"}:
        screenshot_option = "only-on-failure"
    if tracing_option not in {"on", "retain-on-failure", "off"}:
        tracing_option = "off"

    test_name = request.node.name.replace("/", "_").replace("\\", "_")
    trace_path = TRACES_DIR / f"{test_name}_trace.zip"

    print(f"[INFO] Navigating to: {base_url}")

    tracing_started = False
    if tracing_option in {"on", "retain-on-failure"}:
        browser_context.tracing.start(
            screenshots=True, snapshots=True, sources=True
        )
        tracing_started = True

    test_page = browser_context.new_page()

    try:
        test_page.goto(base_url, wait_until="domcontentloaded")
        yield test_page
    finally:
        failed = _test_failed(request)
        print(
            f"[RESULT] Test '{test_name}': "
            f"{'FAILED' if failed else 'PASSED'}"
        )

        # Save screenshot while the page is still open.
        should_screenshot = screenshot_option == "on" or (
            screenshot_option == "only-on-failure" and failed
        )
        if should_screenshot:
            screenshot_path = SCREENSHOTS_DIR / f"{test_name}.png"
            try:
                test_page.screenshot(path=str(screenshot_path), full_page=True)
                _allure_attach_file(
                    screenshot_path,
                    f"{test_name}_screenshot",
                    allure.attachment_type.PNG if allure else None,
                )
                print(f"[SAVE] Screenshot: {screenshot_path}")
            except Exception as exc:
                print(f"[WARN] Could not save screenshot: {exc}")

        # Stop tracing on every path so it cannot leak into the next test.
        if tracing_started:
            try:
                if tracing_option == "on" or failed:
                    browser_context.tracing.stop(path=str(trace_path))
                    print(f"[SAVE] Trace: {trace_path}")
                    if allure is not None:
                        _allure_attach_file(
                            trace_path,
                            f"{test_name}_trace",
                            allure.attachment_type.ZIP,
                        )
                else:
                    browser_context.tracing.stop()
            except Exception as exc:
                print(f"[WARN] Could not stop/save trace: {exc}")

        try:
            test_page.close()
        except Exception:
            pass
