import pytest
from selenium.webdriver.common.by import By

from framework.healing import suggest_locator

pytestmark = pytest.mark.unit


def candidate(**overrides) -> dict:
    base = {"tag": "button", "attrs": {}, "text": "", "parent": "form"}
    return {**base, **overrides}


def test_prefers_data_test_attribute() -> None:
    found = suggest_locator(candidate(attrs={"id": "a", "data-test": "signin"}))
    assert found == (By.CSS_SELECTOR, "[data-test='signin']")


def test_escapes_quote_in_attribute_value() -> None:
    assert suggest_locator(candidate(attrs={"id": "it's"})) == (By.CSS_SELECTOR, "[id='it\\'s']")


def test_text_locator_handles_apostrophe() -> None:
    by, value = suggest_locator(candidate(text="Don't go"))
    assert by == By.XPATH
    assert value == "//button[normalize-space()=\"Don't go\"]"


def test_text_locator_handles_both_quote_kinds() -> None:
    _, value = suggest_locator(candidate(text="it's \"odd\""))
    assert value.startswith("//button[normalize-space()=concat(")


def test_text_locator_normalises_whitespace() -> None:
    _, value = suggest_locator(candidate(text="Sign\n  in"))
    assert value == "//button[normalize-space()='Sign in']"


def test_falls_back_to_tag_without_text_or_attributes() -> None:
    assert suggest_locator(candidate()) == (By.XPATH, "//button")
