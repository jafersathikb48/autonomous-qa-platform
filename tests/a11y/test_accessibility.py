"""axe-core scan. Gate: no new critical violations beyond the recorded allowance."""
import json
import os
from pathlib import Path

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import sync_playwright

from framework.config import settings

pytestmark = pytest.mark.a11y


def test_login_page_accessibility() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(settings.ui_url)
        violations = Axe().run(page).response["violations"]
        browser.close()
    found = [{"id": v["id"], "impact": v["impact"], "nodes": len(v["nodes"])} for v in violations]
    Path("reports").mkdir(exist_ok=True)
    Path("reports/a11y.json").write_text(json.dumps(found, indent=2))
    critical = [v for v in found if v["impact"] == "critical"]
    assert len(critical) <= int(os.getenv("A11Y_MAX_CRITICAL", "0")), critical
