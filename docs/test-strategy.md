# Test strategy

Tests run at four levels: unit and property-based, API and contract, UI (Selenium and Playwright), and non-functional (accessibility, visual, load and a security baseline).

Most logic is tested offline. Live UI tests only cover the critical paths.

Every run is stored, and a test is treated as flaky when its outcome flips on the same revision.

Generated tests are only accepted after syntax and import checks and a passing run against the live API (or, offline, against a local stub built from the spec).

Self-heals are logged and proposed as patches. They are never committed silently.
