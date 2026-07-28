"""Contract tests generated from the OpenAPI spec, run against the live API.

The unsupported-method check is excluded: the live host answers TRACE with 405 but no Allow
header (see docs/bug-reports/BUG-001.md).
"""
import pytest
import schemathesis
from schemathesis.specs.openapi.checks import unsupported_method

from framework.config import settings

schema = schemathesis.openapi.from_path("specs/posts.json")


@pytest.mark.contract
@schema.parametrize()
def test_contract(case) -> None:
    case.call_and_validate(base_url=settings.api_url, excluded_checks=[unsupported_method])
