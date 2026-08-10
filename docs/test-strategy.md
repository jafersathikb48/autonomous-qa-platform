# Test strategy
- **Levels:** unit and property-based, API and contract, UI (Selenium and Playwright), non-functional
  (accessibility, visual, load, security baseline).
- **Pyramid:** most logic is tested offline; live UI tests cover critical paths only.
- **Flakiness:** every run is stored; a test is flaky when outcomes flip on the same revision.
- **AI output:** generated tests are accepted only after syntax, import and mock-server checks.
- **Self-healing:** heals are logged and proposed as patches, never silently committed.
