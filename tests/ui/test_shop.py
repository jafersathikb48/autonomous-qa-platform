import pytest

from framework.config import settings
from framework.pages.shop import CheckoutPage, InventoryPage, LoginPage

pytestmark = pytest.mark.ui


@pytest.mark.smoke
def test_login_success(driver) -> None:
    LoginPage(driver).open().login(settings.user, settings.password)
    assert InventoryPage(driver).title() == "Products"


@pytest.mark.parametrize("user,password,message", [
    ("locked_out_user", "secret_sauce", "locked out"),
    ("standard_user", "wrong", "do not match"),
    ("", "secret_sauce", "Username is required"),
    ("standard_user", "", "Password is required"),
])
def test_login_failures(driver, user: str, password: str, message: str) -> None:
    page = LoginPage(driver).open()
    page.login(user, password)
    assert message in page.error()


@pytest.mark.smoke
def test_checkout(driver) -> None:
    LoginPage(driver).open().login(settings.user, settings.password)
    inventory = InventoryPage(driver)
    inventory.add_to_cart("sauce-labs-backpack")
    assert inventory.cart_count() == 1
    inventory.open_cart()
    assert "Thank you" in CheckoutPage(driver).complete("Test", "User", "600001")
