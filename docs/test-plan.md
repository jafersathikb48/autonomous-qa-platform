# Test plan
## Scope
SauceDemo login and checkout; JSONPlaceholder posts API. Out of scope: Petstore, mobile, payments.

## Risks
| Risk | Level | Mitigation |
|---|---|---|
| Users cannot log in or check out | High | Smoke tests in two tools |
| API contract changes | High | Schema and contract tests |
| Third-party site instability | Medium | Explicit waits, flaky detection |
| Accessibility regressions | Medium | axe scan |

## Entry criteria
Dependencies installed, targets reachable.

## Exit criteria
All smoke tests pass, no open critical defects, no unexplained failures.
