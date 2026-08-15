# Autonomous QA Platform

Classical test automation plus an AI layer: test generation, self-healing locators, flaky-test
detection, failure triage and an MCP server.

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

## Results (GitHub Codespaces)
| Check | Result |
|---|---|
| Unit and API tests | 19 passed (10 unit, 9 API) |
| Selenium UI, self-healing and Playwright | 10 passed |
| Contract tests (unsupported-method check excluded, see BUG-001) | 2 passed |
| Accessibility gate (no critical axe violations) | 1 passed |
| Visual regression (same-day baseline and comparison) | 1 passed |
| Mutation score (`framework/utils.py` only) | 18 of 23 killed (78.3%) |
| Login and checkout time, median of 3 | Selenium 4.96 s, Playwright 3.65 s |

Defects and observations: `docs/bug-reports/` (4 reports).

## How to run
```bash
make setup
make test
pytest -m contract
pytest -m a11y
pytest -m visual      # run twice: the first run records the baseline
make mutation
make dashboard
python -m mcp_server.server
docker compose up -d && GRID_URL=http://localhost:4444 pytest -m ui
make load
make security
```
Real LLM: copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`.

## Structure
`framework/` drivers, pages, healing | `ai/` generator | `intelligence/` history and triage |
`mcp_server/` | `dashboard/` | `tests/` | `docs/` | `perf/` | `security/`

## Limitations
- The failure classifier is trained on a very small mock history; treat labels as hints.
- Dashboard demo data is synthetic.
- The generated-code import check is not a security sandbox. Review code from a real LLM.
- The offline generator and mock server cover GET operations only.
- Petstore is not covered. Reports use pytest-html, not Allure.
- 4 bug reports, all against a public fake API.
- Only some dependencies are version-pinned. Local runs used Python 3.14; CI uses 3.12.
- The visual baseline is not committed; the first run on a new machine records it.
- Firefox, Selenium Grid, k6, ZAP, the real LLM, the MCP protocol connection and CI are untested.

## Screenshots
_Add to `docs/screenshots/`: dashboard, pytest HTML report, CI run._
