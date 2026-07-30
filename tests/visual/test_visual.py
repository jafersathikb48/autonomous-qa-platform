"""First run records the baseline; later runs compare against it."""
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import sync_playwright

from framework.config import settings
from framework.visual import diff_ratio


@pytest.mark.unit
def test_diff_ratio(tmp_path: Path) -> None:
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    Image.new("RGB", (10, 10), "white").save(a)
    changed = Image.new("RGB", (10, 10), "white")
    changed.paste((0, 0, 0), (0, 0, 10, 5))
    changed.save(b)
    assert diff_ratio(a, a) == 0
    assert diff_ratio(a, b) == 0.5


@pytest.mark.visual
def test_login_page_looks_unchanged(tmp_path: Path) -> None:
    baseline = Path("tests/visual/baseline/login.png")
    current = tmp_path / "login.png"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(settings.ui_url, wait_until="networkidle")
        page.screenshot(path=str(current))
        browser.close()
    if not baseline.exists():
        baseline.parent.mkdir(parents=True, exist_ok=True)
        baseline.write_bytes(current.read_bytes())
        pytest.skip("baseline recorded")
    assert diff_ratio(baseline, current) <= 0.01
