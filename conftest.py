from pathlib import Path

import pytest


@pytest.fixture
def driver(request: pytest.FixtureRequest):
    from framework.driver import create_driver

    drv = create_driver()
    yield drv
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        Path("reports/screenshots").mkdir(parents=True, exist_ok=True)
        drv.save_screenshot(f"reports/screenshots/{request.node.name}.png")
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Store every test result for flaky detection and triage."""
    import os

    from intelligence.store import record

    if report.when == "call" or (report.when == "setup" and report.failed):
        error = ""
        if report.failed:
            crash = getattr(report.longrepr, "reprcrash", None)
            error = crash.message if crash else str(report.longrepr)[-500:]
        record(report.nodeid, report.outcome, report.duration, error,
               os.getenv("GITHUB_SHA", "local"))
