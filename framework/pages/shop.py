from selenium.webdriver.common.by import By

from framework.config import settings
from framework.pages.base import BasePage, by_test_id


class LoginPage(BasePage):
    def open(self) -> "LoginPage":
        self.driver.get(settings.ui_url)
        return self

    def login(self, user: str, password: str) -> None:
        self.type(by_test_id("username"), user)
        self.type(by_test_id("password"), password)
        self.click(by_test_id("login-button"))

    def error(self) -> str:
        return self.visible(by_test_id("error")).text


class InventoryPage(BasePage):
    def title(self) -> str:
        return self.visible(by_test_id("title")).text

    def add_to_cart(self, slug: str) -> None:
        self.click(by_test_id(f"add-to-cart-{slug}"))

    def cart_count(self) -> int:
        return int(self.visible((By.CLASS_NAME, "shopping_cart_badge")).text)

    def open_cart(self) -> None:
        self.click(by_test_id("shopping-cart-link"))


class CheckoutPage(BasePage):
    def complete(self, first: str, last: str, postcode: str) -> str:
        self.click(by_test_id("checkout"))
        self.type(by_test_id("firstName"), first)
        self.type(by_test_id("lastName"), last)
        self.type(by_test_id("postalCode"), postcode)
        self.click(by_test_id("continue"))
        self.click(by_test_id("finish"))
        return self.visible(by_test_id("complete-header")).text
