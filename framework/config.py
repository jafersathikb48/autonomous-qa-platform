"""Runtime settings, read from environment variables (and an optional .env file)."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _flag(name: str, default: bool) -> bool:
    """Read a boolean environment variable: 1/true/yes/on are true, anything else is false."""
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


def _url(name: str, default: str) -> str:
    """Read a base URL and drop any trailing slash so paths can be appended safely."""
    return (os.getenv(name, "").strip() or default).rstrip("/")


@dataclass(frozen=True)
class Settings:
    ui_url: str = _url("UI_BASE_URL", "https://www.saucedemo.com")
    api_url: str = _url("API_BASE_URL", "https://jsonplaceholder.typicode.com")
    browser: str = os.getenv("QA_BROWSER", "chrome").strip().lower()
    headless: bool = _flag("HEADLESS", True)
    no_sandbox: bool = _flag("QA_NO_SANDBOX", True)
    grid_url: str = os.getenv("GRID_URL", "").strip()
    user: str = os.getenv("SAUCE_USER", "standard_user")
    password: str = os.getenv("SAUCE_PASSWORD", "secret_sauce")


settings = Settings()
