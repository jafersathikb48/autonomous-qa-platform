# Autonomous QA Platform

[![CI](https://img.shields.io/github/actions/workflow/status/jafersathikb48/autonomous-qa-platform/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/jafersathikb48/autonomous-qa-platform/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE) ![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white) ![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white) ![Selenium](https://img.shields.io/badge/Selenium-43B02A?style=flat-square&logo=selenium&logoColor=white) ![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white)

A Python test-automation project. The bottom half is regular UI, API and non-functional test suites. On top of that there's an automation layer: test generation from an OpenAPI spec, self-healing locators, flaky-test detection, failure triage, and an MCP server that exposes all of it as tools.

The suites run against two public sites made for practising test automation: [SauceDemo](https://www.saucedemo.com), a demo shop from Sauce Labs, and [JSONPlaceholder](https://jsonplaceholder.typicode.com), a fake REST API. Every run is recorded in SQLite, which is what the flaky detection, failure clustering and dashboard work from.

<img src="docs/images/quality-dashboard.png" alt="Quality dashboard showing pass rate by revision, flaky tests, slowest tests, failure clusters and mutation score">

The dashboard above shows real history from my local runs (see [Results](#results)): every suite run at two commits, including one failure that the second commit fixed.

## What it does

The test suites:

- Selenium (page objects) and Playwright tests for login and checkout
- JSON-schema checks on the API, plus Schemathesis tests generated from the OpenAPI spec in `specs/posts.json`
- An axe-core accessibility scan, screenshot comparison, a k6 load script and an OWASP ZAP passive baseline script

And the layer on top:

- **Self-healing locators.** When a locator fails, nearby elements are scored on attributes, text, tag and parent, and the best match is used and logged to `reports/heals.jsonl`. The tests give it a stale login-button locator on the live SauceDemo page and check that it finds the real button and logs in.
- **Test generation.** It writes pytest API tests from an OpenAPI spec and only keeps them if they parse, pass a static safety check and pass against the live API in the spec's `servers` entry. With `ANTHROPIC_API_KEY` set it uses Claude; otherwise an offline rule-based generator writes one test per GET operation. `--offline` validates against a local stub built from the spec instead.
- **Flaky detection.** Each passed or failed test is stored with its git revision. A test counts as flaky when its outcome flips between runs of the same revision (using a Wilson lower bound).
- **Failure triage.** Failures are grouped by a normalised error signature and labelled as timing, data, environment or real bug by a small TF-IDF + logistic regression classifier.

There's also a Streamlit dashboard, an MCP server over stdio, and the usual QA paperwork under `docs/`: test strategy, test plan, test-case workbook, bug reports and a Selenium vs Playwright comparison.

## How it works

```mermaid
flowchart LR
  S[OpenAPI spec] --> G[Test generator] --> V[Validate against live API]
  V --> P[pytest suites]
  P --> H[(SQLite history)] --> F[Flaky detection] --> D[Dashboard]
  H --> T[Triage and classifier] --> D
  P --> L[Self-healing log] --> D
  M[MCP server] --> G
  M --> P
  M --> F
  M --> T
```

```text
framework/       settings, driver factory, page objects, self-healing finder, helpers, image diff
ai/              test generator, providers (Claude and offline rule-based), local spec stub
intelligence/    run history, flaky detection, failure classifier and triage
mcp_server/      MCP tools and stdio server
dashboard/       Streamlit dashboard
tests/           unit, api, ui, playwright, healing, contract, a11y, visual, ai suites
scripts/         timing comparison, mutation report, defect verification
perf/ security/  k6 load script and ZAP baseline script
docs/            strategy, plan, test cases, bug reports, tool comparison
```

`conftest.py` provides the `driver` fixture (it takes a screenshot on failure) and records every result in the run history.

Tools used: pytest with xdist, pytest-html and Hypothesis; Selenium 4 (Chrome, Firefox, Grid) and Playwright; requests, jsonschema and Schemathesis; axe-playwright-python and Pillow; SQLite, scikit-learn and the Anthropic SDK (optional); Streamlit and pandas; the MCP Python SDK (FastMCP); mutmut and Ruff; k6 and ZAP through Docker; Docker Compose (Grid hub bound to localhost), a Dev Container and GitHub Actions.

## Running it

You need Python 3.12 or newer and Chrome. Docker is only needed for Selenium Grid, k6 and ZAP.

```bash
git clone https://github.com/jafersathikb48/autonomous-qa-platform.git
cd autonomous-qa-platform
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
make setup
cp .env.example .env
```

`make setup` installs `requirements.txt` and Playwright's Chromium. Without `make`, just run the two commands from the `Makefile`.

Settings come from environment variables or `.env` (which is gitignored):

| Variable | Default | Purpose |
|---|---|---|
| `UI_BASE_URL` | `https://www.saucedemo.com` | Web app under test |
| `API_BASE_URL` | `https://jsonplaceholder.typicode.com` | API under test |
| `QA_BROWSER` | `chrome` | `chrome` or `firefox` for Selenium |
| `HEADLESS` | `1` | `0` shows the browser |
| `QA_NO_SANDBOX` | `1` | Adds Chrome's `--no-sandbox`; set `0` on a normal desktop |
| `GRID_URL` | empty | Selenium Grid hub; empty means a local browser |
| `SAUCE_USER`, `SAUCE_PASSWORD` | demo credentials | SauceDemo login |
| `QA_DB` | `reports/history.db` | SQLite run history |
| `A11Y_MAX_CRITICAL` | `0` | Allowed critical accessibility violations |
| `ANTHROPIC_API_KEY` | empty | Turns on the real LLM for test generation |
| `ANTHROPIC_MODEL` | `claude-sonnet-5-5` | Model used with the key |

```bash
make test                   # unit and api suites, then ui, healing and playwright
pytest -m unit              # offline tests only
pytest -m contract          # Schemathesis tests from specs/posts.json
pytest -m a11y              # axe scan, writes reports/a11y.json
pytest -m visual            # run twice: the first run records the baseline
make mutation               # mutation testing of framework/utils.py
make dashboard              # dashboard over the recorded history (127.0.0.1:8501)
python -m ai.generator specs/posts.json                     # generate into generated/, validate against the live API
python -m ai.generator specs/posts.json --offline           # validate against a local stub instead
python -m ai.generator specs/posts.json "GET /posts/{id}"   # optional requirement narrows the paths
python -m mcp_server.server                                 # MCP server over stdio
docker compose up -d && GRID_URL=http://localhost:4444 pytest -m ui
make load                   # k6 (Docker)
make security               # ZAP baseline (Docker)
ruff check .                # lint, same as CI
```

When the generator accepts its tests it prints something like `{'accepted': True, 'file': 'generated/test_generated.py', 'validated_against': 'https://jsonplaceholder.typicode.com'}` and exits 0. If it rejects them (unsafe code, failing tests, an unreadable spec or a provider error) it prints why and exits 1. Validation needs network access unless you pass `--offline`.

Markers are `unit`, `api`, `ui`, `playwright`, `healing`, `contract`, `a11y`, `visual` and `smoke`. Add `--html=reports/report.html` for an HTML report.

The MCP server has four tools: `run_suite`, `get_flaky_tests`, `generate_tests_from_spec` (only for specs inside `specs/`, with an optional `offline` flag) and `summarize_failures`.

## Results

From my local runs on 2026-12-22 (Windows 11, Python 3.13, Chrome) against the live SauceDemo and JSONPlaceholder sites. These can change if the sites change. CI runs ruff and then the unit, API, contract, Selenium, self-healing, Playwright and accessibility suites on Ubuntu with Python 3.12.

| Check | Result |
|---|---|
| `ruff check .` and `mypy` | No issues |
| Unit tests (offline) | 42 passed |
| API tests, including generated tests checked against the live API | 10 passed |
| Contract tests (unsupported-method check excluded, see BUG-001) | 2 passed |
| Selenium UI and self-healing on live SauceDemo | 8 passed |
| Playwright | 2 passed |
| Accessibility gate (no critical axe violations; 2 moderate ones reported) | 1 passed |
| Visual regression (baseline recorded, then compared) | 1 passed |
| Mutation score (`framework/utils.py` only) | 18 of 23 mutants killed (78.3%) |
| Rule-based test generation | Accepted against JSONPlaceholder, 3 test cases |
| Login + checkout time, median of 3 (`python -m scripts.compare_timings`) | Selenium 17.17 s, Playwright 8.56 s, including pytest start-up |

The timings are from one machine, so take them as a rough comparison (more in `docs/selenium-vs-playwright.md`).

The defects I found are in `docs/bug-reports/`. All four are against JSONPlaceholder, which doesn't validate or store writes, so most are expected behaviour for a fake API.

## Limitations

- The failure classifier is trained on 16 hand-written error messages (four per cause), so its labels are hints at best.
- The check on generated code restricts imports, a few built-ins and some `os` attributes. It catches mistakes but it isn't a security sandbox.
- Generated tests run against the live API during validation. The safety check limits what they can do, but code from a real LLM should still be reviewed.
- The rule-based generator and the local spec stub only handle GET operations.
- Only some dependencies are pinned. CI uses Python 3.12, while my last local run was on Python 3.13.
- The visual baseline isn't committed, so the first run on a new machine records it.
- I haven't tested Firefox, Selenium Grid, k6, ZAP, the real LLM provider or a real MCP client connection.

## License

[MIT](LICENSE). Made by [Jafer Sathik B](https://github.com/jafersathikb48).
