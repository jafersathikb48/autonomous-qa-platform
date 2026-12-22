# Selenium vs Playwright

Same two flows (login, checkout), headless, median wall time of 3 runs including startup, measured on Windows-11-10.0.26300-SP0 (2026-12-22). Small sample: indicative only.

| Tool | Seconds |
|---|---|
| Selenium | 17.17 |
| Playwright | 8.56 |

- Selenium: W3C standard, many languages, Grid for scale; explicit waits are manual.
- Playwright: auto-waiting and tracing built in; patched browser builds.
