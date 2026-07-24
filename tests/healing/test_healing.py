import json
from pathlib import Path

import pytest
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By

from framework.healing import SelfHealingFinder

pytestmark = pytest.mark.healing
PAGE = (Path(__file__).parent / "fixtures" / "mutated.html").resolve().as_uri()


def test_heals_renamed_button(driver, tmp_path: Path) -> None:
    driver.get(PAGE)
    finder = SelfHealingFinder(driver, tmp_path / "heals.jsonl")
    element = finder.find((By.ID, "login-button"), {
        "tag": "button", "attrs": {"id": "login-button"}, "text": "Login", "parent": "form"})
    assert element.get_attribute("id") == "login-btn-v2"
    heal = json.loads((tmp_path / "heals.jsonl").read_text())
    assert heal["proposed"][1] == "[data-test='signin']"


def test_does_not_heal_unrelated_element(driver, tmp_path: Path) -> None:
    driver.get(PAGE)
    finder = SelfHealingFinder(driver, tmp_path / "heals.jsonl")
    with pytest.raises(NoSuchElementException):
        finder.find((By.ID, "delete-account"), {
            "tag": "table", "attrs": {"id": "delete-account"}, "text": "Erase everything",
            "parent": "section"})
