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
