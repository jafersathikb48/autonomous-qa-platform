"""Self-healing locators: when a locator fails, pick the most similar element and log it."""
import json
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement

SNAPSHOT_JS = """
return Array.from(document.querySelectorAll(arguments[0])).map(e => ({
  element: e, tag: e.tagName.toLowerCase(),
  attrs: Object.fromEntries(Array.from(e.attributes).map(a => [a.name, a.value])),
  text: (e.innerText || e.value || '').trim(),
  parent: e.parentElement ? e.parentElement.tagName.toLowerCase() : ''}));
"""


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() if a and b else 0.0


def score(fingerprint: dict[str, Any], candidate: dict[str, Any]) -> float:
    """Weighted, explainable similarity in [0, 1]: attributes, text, tag, neighbourhood."""
    attrs = fingerprint.get("attrs", {})
    attr = sum(_similar(v, candidate["attrs"].get(k, "")) for k, v in attrs.items())
    attr /= max(len(attrs), 1)
    return (0.45 * attr + 0.30 * _similar(fingerprint.get("text", ""), candidate["text"])
            + 0.15 * (fingerprint.get("tag") == candidate["tag"])
            + 0.10 * (fingerprint.get("parent") == candidate["parent"]))


def _css_value(value: str) -> str:
    """Escape a value for use inside a single-quoted CSS attribute selector."""
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _xpath_literal(value: str) -> str:
    """Quote a string for XPath, using concat() when it holds both quote characters."""
    if "'" not in value:
        return f"'{value}'"
    if '"' not in value:
        return f'"{value}"'
    parts = value.split("'")
    return "concat(" + ", \"'\", ".join(f"'{part}'" for part in parts) + ")"


def suggest_locator(candidate: dict[str, Any]) -> tuple[str, str]:
    for name in ("data-test", "id", "name"):
        if candidate["attrs"].get(name):
            return By.CSS_SELECTOR, f"[{name}='{_css_value(candidate['attrs'][name])}']"
    text = " ".join(candidate["text"].split())
    if not text:
        return By.XPATH, f"//{candidate['tag']}"
    return By.XPATH, f"//{candidate['tag']}[normalize-space()={_xpath_literal(text)}]"


class SelfHealingFinder:
    def __init__(self, driver: WebDriver, log: Path = Path("reports/heals.jsonl"),
                 threshold: float = 0.5) -> None:
        self.driver, self.log, self.threshold = driver, log, threshold

    def find(self, locator: tuple[str, str], fingerprint: dict[str, Any]) -> WebElement:
        try:
            return self.driver.find_element(*locator)
        except NoSuchElementException:
            candidates = self.driver.execute_script(SNAPSHOT_JS, "input,button,a,select,textarea")
            scored = [(score(fingerprint, c), c) for c in candidates]
            if not scored:
                raise
            best_score, best = max(scored, key=lambda pair: pair[0])
            if best_score < self.threshold:
                raise
            self.log.parent.mkdir(parents=True, exist_ok=True)
            entry = {"old": list(locator), "proposed": list(suggest_locator(best)),
                     "score": round(best_score, 3)}
            with self.log.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
            return best["element"]
