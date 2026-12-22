"""Driver factory for Chrome and Firefox, local or Selenium Grid."""
from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver

from framework.config import settings


def _chrome_options() -> webdriver.ChromeOptions:
    options = webdriver.ChromeOptions()
    arguments = ["--disable-dev-shm-usage", "--window-size=1366,900"]
    if settings.no_sandbox:
        arguments.append("--no-sandbox")
    if settings.headless:
        arguments.append("--headless=new")
    for arg in arguments:
        options.add_argument(arg)
    options.add_experimental_option("prefs", {
        "credentials_enable_service": False,
        "profile.password_manager_leak_detection": False})
    return options


def _firefox_options() -> webdriver.FirefoxOptions:
    options = webdriver.FirefoxOptions()
    if settings.headless:
        options.add_argument("-headless")
    return options


def create_driver(browser: str | None = None) -> WebDriver:
    browser = (browser or settings.browser).lower()
    if browser == "chrome":
        chrome = _chrome_options()
        if settings.grid_url:
            return webdriver.Remote(command_executor=settings.grid_url, options=chrome)
        return webdriver.Chrome(options=chrome)
    if browser == "firefox":
        firefox = _firefox_options()
        if settings.grid_url:
            return webdriver.Remote(command_executor=settings.grid_url, options=firefox)
        return webdriver.Firefox(options=firefox)
    raise ValueError(f"unsupported browser: {browser}")
