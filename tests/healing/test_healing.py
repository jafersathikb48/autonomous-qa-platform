"""Self-healing against the live SauceDemo login page.

The locators below are stale on purpose: they stand for a test written against an older
release where the login button had a different id. The finder must recover the real button
from its recorded fingerprint, or refuse when nothing on the page resembles it.
"""
import json
from pathlib import Path

import pytest
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By

from framework.config import settings
from framework.healing import SelfHealingFinder
from framework.pages.base import by_test_id
from framework.pages.shop import InventoryPage, LoginPage

pytestmark = pytest.mark.healing

STALE_LOGIN = (By.ID, "login-btn")
LOGIN_FINGERPRINT = {"tag": "input", "text": "Login", "parent": "form",
                     "attrs": {"id": "login-btn", "type": "submit", "class": "submit-button"}}


def test_heals_stale_login_locator_and_logs_in(driver, tmp_path: Path) -> None:
    page = LoginPage(driver).open()
    page.type(by_test_id("username"), settings.user)
    page.type(by_test_id("password"), settings.password)
    finder = SelfHealingFinder(driver, tmp_path / "heals.jsonl")
    finder.find(STALE_LOGIN, LOGIN_FINGERPRINT).click()
    assert InventoryPage(driver).title() == "Products"
    heal = json.loads((tmp_path / "heals.jsonl").read_text(encoding="utf-8"))
    assert heal["old"] == list(STALE_LOGIN)
    assert heal["proposed"][1] == "[data-test='login-button']"


def test_does_not_heal_unrelated_element(driver, tmp_path: Path) -> None:
    LoginPage(driver).open()
    finder = SelfHealingFinder(driver, tmp_path / "heals.jsonl")
    with pytest.raises(NoSuchElementException):
        finder.find((By.ID, "delete-account"), {
            "tag": "table", "attrs": {"id": "delete-account"}, "text": "Erase everything",
            "parent": "section"})
    assert not (tmp_path / "heals.jsonl").exists()
