<div align="center">

# Autonomous QA Platform

**A Python test-automation project that pairs classical UI, API and non-functional suites with an AI-assisted layer: test generation, self-healing locators, flaky-test detection, failure triage and an MCP server.**

[![CI](https://img.shields.io/github/actions/workflow/status/jafersathikb48/autonomous-qa-platform/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/jafersathikb48/autonomous-qa-platform/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE) ![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white) ![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white) ![Selenium](https://img.shields.io/badge/Selenium-43B02A?style=flat-square&logo=selenium&logoColor=white) ![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white)

[Overview](#overview) · [Features](#features) · [Architecture](#architecture) · [Getting Started](#getting-started) · [Usage](#usage) · [Results](#test-results-recorded-by-the-author) · [Limitations](#limitations)

</div>

---

## Overview

The suites run against two public demo targets: [SauceDemo](https://www.saucedemo.com) (web shop UI) and [JSONPlaceholder](https://jsonplaceholder.typicode.com) (fake REST API).

On top of the test suites, an intelligence layer records every run in SQLite, detects flaky tests, groups failures into labelled clusters, and exposes these capabilities as tools through an MCP server.

## Features

| Area | Capability |
|---|---|
| **UI tests** | Selenium (page-object model) and Playwright, covering login and checkout. |
| **API and contract tests** | Hand-written JSON-schema checks plus Schemathesis tests generated from the OpenAPI spec in `specs/posts.json`. |
| **Self-healing locators** | When a locator fails, candidate elements are scored on attributes, text, tag and parent. The best match is used and logged to `reports/heals.jsonl`. |
| **Test generation** | Produces pytest API tests from an OpenAPI spec and accepts them only if they parse, pass a static safety check and pass against a local mock server. Uses an offline mock provider by default, or Claude when `ANTHROPIC_API_KEY` is set. |
| **Run history and flaky detection** | Every passed or failed test is stored in SQLite. A test is flaky when its outcome flips between runs of the same revision (Wilson lower bound). |
| **Failure triage** | Failures are grouped by normalised error signature and labelled (timing, data, environment, real bug) by a small TF-IDF and logistic-regression classifier. |
| **Non-functional checks** | axe-core accessibility scan, screenshot comparison, k6 load script and an OWASP ZAP passive baseline script. |
| **Dashboard and MCP** | A Streamlit quality dashboard and an MCP server (stdio) exposing the AI layer. |
| **Documentation** | Test strategy, test plan, test-case workbook, bug reports and a Selenium-versus-Playwright comparison under `docs/`. |

<!--
SCREENSHOTS: add your own images to docs/images/, then remove the comment markers
around this block. Capture the dashboard after `make dashboard` (it seeds demo data).

## Screenshots

| Quality dashboard | pytest HTML report |
|---|---|
| <img src="docs/images/quality-dashboard.png" alt="Streamlit quality dashboard with pass rate, flaky tests and failure clusters"> | <img src="docs/images/pytest-report.png" alt="pytest-html report from a test run"> |
-->

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python (CI uses 3.12) |
| Test runner | pytest, pytest-xdist, pytest-html, Hypothesis |
| UI automation | Selenium 4 (Chrome, Firefox, Selenium Grid), Playwright |
| API testing | requests, jsonschema, Schemathesis |
| Accessibility and visual | axe-playwright-python, Pillow |
| Intelligence | SQLite, scikit-learn, Anthropic SDK (optional) |
| Reporting | Streamlit, pandas |
| Integration | MCP Python SDK (FastMCP) |
| Test quality | mutmut (mutation testing of `framework/utils.py`) |
| Load and security | k6, OWASP ZAP (both via Docker) |
| Infrastructure | Docker Compose, Dev Container, GitHub Actions |

## Architecture

```mermaid
flowchart LR
  S[OpenAPI spec] --> G[Test generator] --> V[Validate on mock server]
  V --> P[pytest suites]
  P --> H[(SQLite history)] --> F[Flaky detection] --> D[Dashboard]
  H --> T[Triage and classifier] --> D
  P --> L[Self-healing log] --> D
  M[MCP server] --> G
  M --> P
  M --> F
  M --> T
```

| Path | Responsibility |
|---|---|
| `framework/` | Settings, driver factory, page objects, self-healing finder, helpers, image diff |
| `ai/` | Test generator, LLM providers (mock and Anthropic), OpenAPI mock server |
| `intelligence/` | Run history, flaky detection, failure classifier and triage |
| `mcp_server/` | MCP tools and stdio server |
| `dashboard/` | Streamlit dashboard |
| `tests/` | `unit`, `api`, `ui`, `playwright`, `healing`, `contract`, `a11y`, `visual`, `ai` suites |
| `scripts/` | Demo-data seeding, timing comparison, mutation report, defect verification |
| `perf/`, `security/` | k6 load script and ZAP baseline script |
| `docs/` | Strategy, plan, test cases, bug reports, tool comparison |

`conftest.py` provides the `driver` fixture (screenshot on failure) and records each result in the run history.

## Getting Started

### Prerequisites

- Python 3.12 or newer, and Chrome for the Selenium tests
- Docker, only for the Selenium Grid, k6 and ZAP

### Installation

```bash
git clone https://github.com/jafersathikb48/autonomous-qa-platform.git
cd autonomous-qa-platform
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
make setup
```

`make setup` installs `requirements.txt` and the Playwright Chromium browser. Without `make`, run the two commands in the `Makefile` directly.

### Configuration

Settings are read from environment variables or a `.env` file:

```bash
cp .env.example .env
```

| Variable | Default | Purpose |
|---|---|---|
| `UI_BASE_URL` | `https://www.saucedemo.com` | Web application under test |
| `API_BASE_URL` | `https://jsonplaceholder.typicode.com` | API under test |
| `QA_BROWSER` | `chrome` | `chrome` or `firefox` for Selenium tests |
| `HEADLESS` | `1` | Set to `0` to show the browser |
| `QA_NO_SANDBOX` | `1` | Adds Chrome's `--no-sandbox`; set to `0` on a normal desktop |
| `GRID_URL` | empty | Selenium Grid hub URL; empty runs a local browser |
| `SAUCE_USER`, `SAUCE_PASSWORD` | demo credentials | SauceDemo login |
| `QA_DB` | `reports/history.db` | SQLite run history |
| `A11Y_MAX_CRITICAL` | `0` | Allowed critical accessibility violations |
| `ANTHROPIC_API_KEY` | empty | Enables the real LLM provider for test generation |
| `ANTHROPIC_MODEL` | `claude-sonnet-5-5` | Model used when the key is set |

Never commit `.env`; it is listed in `.gitignore`.

## Usage

```bash
make test                   # unit and api suites, then ui, healing and playwright suites
pytest -m unit              # offline tests only
pytest -m contract          # Schemathesis tests from specs/posts.json
pytest -m a11y              # axe accessibility scan, writes reports/a11y.json
pytest -m visual            # run twice: the first run records the baseline
make mutation               # mutation testing of framework/utils.py
make dashboard              # seeds synthetic demo data, then starts Streamlit
python -m ai.generator specs/posts.json   # generate and validate API tests into generated/
python -m mcp_server.server               # MCP server over stdio
docker compose up -d && GRID_URL=http://localhost:4444 pytest -m ui
make load                   # k6 load test (Docker)
make security               # ZAP baseline scan (Docker)
```

Pytest markers: `unit`, `api`, `ui`, `playwright`, `healing`, `contract`, `a11y`, `visual` and `smoke`. HTML reports can be produced with `--html=reports/report.html`.

**MCP tools:** `run_suite`, `get_flaky_tests`, `generate_tests_from_spec` (specs inside `specs/` only) and `summarize_failures`.

## Test Results Recorded by the Author

> These figures were recorded by the project author in an earlier GitHub Codespaces run. They were not re-run when this documentation was last updated.

| Check | Result |
|---|---|
| Unit and API tests | 19 passed (10 unit, 9 API) |
| Selenium UI, self-healing and Playwright | 10 passed |
| Contract tests (unsupported-method check excluded, see BUG-001) | 2 passed |
| Accessibility gate (no critical axe violations) | 1 passed |
| Visual regression (same-day baseline and comparison) | 1 passed |
| Mutation score (`framework/utils.py` only) | 18 of 23 killed (78.3%) |
| Login and checkout time, median of 3 | Selenium 4.96 s, Playwright 3.65 s |

Defects and observations are in `docs/bug-reports/` (4 reports, all against a public fake API).

## Limitations

- The failure classifier is trained on a very small mock history; treat labels as hints.
- Dashboard demo data is synthetic.
- The generated-code check restricts imports, a few built-ins and `os` attributes. It is a guard against mistakes, not a security sandbox; review code produced by a real LLM.
- The offline generator and mock server cover GET operations only.
- Petstore is not covered. Reports use pytest-html, not Allure.
- Only some dependencies are version-pinned. CI uses Python 3.12; the author's local runs used Python 3.14.
- The visual baseline is not committed; the first run on a new machine records it.
- Firefox, Selenium Grid, k6, ZAP, the real LLM and the MCP protocol connection are untested.

## License

Released under the [MIT License](LICENSE).

## Author

**Jafer Sathik B** · [@jafersathikb48](https://github.com/jafersathikb48)
