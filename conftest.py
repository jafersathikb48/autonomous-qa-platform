import os
import sqlite3
import warnings
from pathlib import Path

import pytest

from framework.utils import slugify

SCREENSHOT_DIR = Path("reports/screenshots")
RECORDED_OUTCOMES = {"passed", "failed"}


def _save_failure_screenshot(drv, request: pytest.FixtureRequest) -> None:
    report = getattr(request.node, "rep_call", None)
    if report is None or not report.failed:
        return
    try:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        drv.save_screenshot(str(SCREENSHOT_DIR / f"{slugify(request.node.name)}.png"))
    except Exception as err:  # a failed screenshot must never hide the real test failure
        warnings.warn(f"could not save failure screenshot: {err}", stacklevel=2)


@pytest.fixture
def driver(request: pytest.FixtureRequest):
    from framework.driver import create_driver

    drv = create_driver()
    try:
        yield drv
    finally:
        try:
            _save_failure_screenshot(drv, request)
        finally:
            drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Store every passed or failed test result for flaky detection and triage."""
    from intelligence.store import record

    if os.getenv("PYTEST_XDIST_WORKER"):
        return  # with pytest-xdist the controller receives and records every worker report
    if report.when == "call" or (report.when == "setup" and report.failed):
        if report.outcome not in RECORDED_OUTCOMES:
            return
        error = ""
        if report.failed:
            crash = getattr(report.longrepr, "reprcrash", None)
            error = crash.message if crash else str(report.longrepr)[-500:]
        try:
            record(report.nodeid, report.outcome, report.duration, error,
                   os.getenv("GITHUB_SHA", "local"))
        except sqlite3.Error as err:
            warnings.warn(f"could not record test history: {err}", stacklevel=2)
