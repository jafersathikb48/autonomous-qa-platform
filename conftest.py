import os
import sqlite3
import subprocess
import warnings
from functools import cache
from pathlib import Path

import pytest

from framework.utils import slugify

SCREENSHOT_DIR = Path("reports/screenshots")
RECORDED_OUTCOMES = {"passed", "failed"}


@cache
def current_revision() -> str:
    """Commit the results belong to: GITHUB_SHA in CI, else the local git HEAD, else 'local'."""
    if os.getenv("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"][:7]
    try:
        done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError):
        return "local"
    return done.stdout.strip() or "local"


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


def _error_text(report: pytest.TestReport) -> str:
    """Short error for triage: pytest's crash message, or the first 'E' line when the crash
    message is only a file location (as for a missing fixture)."""
    crash = getattr(report.longrepr, "reprcrash", None)
    message = crash.message.strip() if crash else ""
    if " " in message:
        return message
    details = [line[1:].strip() for line in report.longreprtext.splitlines()
               if line.startswith("E ")]
    return details[0] if details else (message or report.longreprtext[-500:])


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    """Store every passed or failed test result for flaky detection and triage."""
    from intelligence.store import record

    if os.getenv("PYTEST_XDIST_WORKER"):
        return  # with pytest-xdist the controller receives and records every worker report
    if report.when == "call" or (report.when == "setup" and report.failed):
        if report.outcome not in RECORDED_OUTCOMES:
            return
        error = _error_text(report) if report.failed else ""
        try:
            record(report.nodeid, report.outcome, report.duration, error, current_revision())
        except sqlite3.Error as err:
            warnings.warn(f"could not record test history: {err}", stacklevel=2)
