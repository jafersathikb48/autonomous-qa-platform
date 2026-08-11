# Selenium vs Playwright

Same two flows (login, checkout), headless, median wall time of 3 runs including startup,
measured in GitHub Codespaces. Small sample: indicative only.

| Tool | Seconds |
|---|---|
| Selenium | 4.96 |
| Playwright | 3.65 |

- Selenium: W3C standard, many languages, Grid for scale; explicit waits are manual.
- Playwright: auto-waiting and tracing built in; patched browser builds.
