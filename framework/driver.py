"""Driver factory for Chrome and Firefox, local or Selenium Grid."""
from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver

from framework.config import settings


def create_driver(browser: str = settings.browser) -> WebDriver:
    if browser == "chrome":
        options = webdriver.ChromeOptions()
        for arg in ("--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,900"):
            options.add_argument(arg)
        options.add_experimental_option("prefs", {
            "credentials_enable_service": False,
            "profile.password_manager_leak_detection": False})
        if settings.headless:
            options.add_argument("--headless=new")
    elif browser == "firefox":
        options = webdriver.FirefoxOptions()
        if settings.headless:
            options.add_argument("-headless")
    else:
        raise ValueError(f"unsupported browser: {browser}")
    if settings.grid_url:
        return webdriver.Remote(command_executor=settings.grid_url, options=options)
    cls = webdriver.Chrome if browser == "chrome" else webdriver.Firefox
    return cls(options=options)
