import pytest

from framework import config

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("raw,expected", [("1", True), ("true", True), ("YES", True),
                                          ("0", False), ("off", False), ("nonsense", False)])
def test_flag_parses_common_values(monkeypatch: pytest.MonkeyPatch, raw: str,
                                   expected: bool) -> None:
    monkeypatch.setenv("QA_TEST_FLAG", raw)
    assert config._flag("QA_TEST_FLAG", not expected) is expected


def test_flag_uses_default_when_unset_or_blank(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QA_TEST_FLAG", raising=False)
    assert config._flag("QA_TEST_FLAG", True) is True
    monkeypatch.setenv("QA_TEST_FLAG", "  ")
    assert config._flag("QA_TEST_FLAG", False) is False


def test_url_drops_trailing_slash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QA_TEST_URL", "http://example.test/")
    assert config._url("QA_TEST_URL", "http://fallback.test") == "http://example.test"
    monkeypatch.delenv("QA_TEST_URL")
    assert config._url("QA_TEST_URL", "http://fallback.test/") == "http://fallback.test"
