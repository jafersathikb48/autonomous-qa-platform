"""Time the same critical flows in Selenium and Playwright (3 runs each)."""
import statistics
import subprocess
import sys
import time
from pathlib import Path

SUITES = {"Selenium": ["tests/ui/test_shop.py", "-k", "test_login_success or test_checkout"],
          "Playwright": ["tests/playwright/test_flows.py"]}


def main() -> None:
    rows = []
    for name, args in SUITES.items():
        times = []
        for _ in range(3):
            start = time.perf_counter()
            subprocess.run([sys.executable, "-m", "pytest", "-q", *args], check=True,
                           capture_output=True)
            times.append(time.perf_counter() - start)
        rows.append(f"| {name} | {statistics.median(times):.2f} |")
        print(rows[-1])
    Path("docs/selenium-vs-playwright.md").write_text(
        "# Selenium vs Playwright\n\nSame two flows (login, checkout), headless Chromium-family, "
        "median wall time of 3 runs including startup. Small sample: indicative only.\n\n"
        "| Tool | Seconds |\n|---|---|\n" + "\n".join(rows) + "\n\n"
        "- Selenium: W3C standard, many languages, Grid for scale; explicit waits are manual.\n"
        "- Playwright: auto-waiting and tracing built in; patched browser builds.\n")


if __name__ == "__main__":
    main()
