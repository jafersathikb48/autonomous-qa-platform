import pytest
from playwright.sync_api import expect, sync_playwright

from framework.config import settings

pytestmark = pytest.mark.playwright


@pytest.fixture
def page():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=settings.headless)
        tab = browser.new_page()
        tab.goto(settings.ui_url)
        yield tab
        browser.close()


def login(page) -> None:
    page.fill("[data-test=username]", settings.user)
    page.fill("[data-test=password]", settings.password)
    page.click("[data-test=login-button]")


def test_login_success(page) -> None:
    login(page)
    expect(page.locator("[data-test=title]")).to_have_text("Products")


def test_checkout(page) -> None:
    login(page)
    page.click("[data-test=add-to-cart-sauce-labs-backpack]")
    page.click("[data-test=shopping-cart-link]")
    page.click("[data-test=checkout]")
    for field, value in (("firstName", "Test"), ("lastName", "User"), ("postalCode", "600001")):
        page.fill(f"[data-test={field}]", value)
    page.click("[data-test=continue]")
    page.click("[data-test=finish]")
    expect(page.locator("[data-test=complete-header]")).to_contain_text("Thank you")
