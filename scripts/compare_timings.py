"""Time the same critical flows in Selenium and Playwright (3 runs each)."""
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

SUITES = {"Selenium": ["tests/ui/test_shop.py", "-k", "test_login_success or test_checkout"],
          "Playwright": ["tests/playwright/test_flows.py"]}
RUNS = 3


def time_suite(args: list[str]) -> list[float]:
    times = []
    for _ in range(RUNS):
        start = time.perf_counter()
        done = subprocess.run([sys.executable, "-m", "pytest", "-q", *args],
                              capture_output=True, text=True)
        if done.returncode != 0:
            sys.exit(f"pytest failed for {args}:\n{done.stdout[-1500:]}")
        times.append(time.perf_counter() - start)
    return times


def main() -> None:
    rows = []
    for name, args in SUITES.items():
        rows.append(f"| {name} | {statistics.median(time_suite(args)):.2f} |")
        print(rows[-1])
    Path("docs/selenium-vs-playwright.md").write_text(
        "# Selenium vs Playwright\n\nSame two flows (login, checkout), headless, median wall "
        f"time of {RUNS} runs including startup, measured on {platform.platform()}. "
        "Small sample: indicative only.\n\n"
        "| Tool | Seconds |\n|---|---|\n" + "\n".join(rows) + "\n\n"
        "- Selenium: W3C standard, many languages, Grid for scale; explicit waits are manual.\n"
        "- Playwright: auto-waiting and tracing built in; patched browser builds.\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
