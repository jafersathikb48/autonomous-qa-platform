import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    ui_url: str = os.getenv("UI_BASE_URL", "https://www.saucedemo.com")
    api_url: str = os.getenv("API_BASE_URL", "https://jsonplaceholder.typicode.com")
    browser: str = os.getenv("QA_BROWSER", "chrome")
    headless: bool = os.getenv("HEADLESS", "1") == "1"
    grid_url: str = os.getenv("GRID_URL", "")
    user: str = os.getenv("SAUCE_USER", "standard_user")
    password: str = os.getenv("SAUCE_PASSWORD", "secret_sauce")


settings = Settings()
