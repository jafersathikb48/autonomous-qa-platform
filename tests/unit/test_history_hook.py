from types import SimpleNamespace

import pytest

import conftest

pytestmark = pytest.mark.unit


def report(**overrides) -> SimpleNamespace:
    base = {"when": "call", "outcome": "passed", "failed": False, "nodeid": "t::x",
            "duration": 0.1, "longrepr": None, "longreprtext": ""}
    return SimpleNamespace(**{**base, **overrides})


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    calls: list[tuple] = []
    monkeypatch.setattr("intelligence.store.record", lambda *args: calls.append(args))
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    return calls


def test_records_passed_call(recorded: list[tuple]) -> None:
    conftest.pytest_runtest_logreport(report())
    assert [c[:2] for c in recorded] == [("t::x", "passed")]


def test_skips_skipped_and_teardown_reports(recorded: list[tuple]) -> None:
    conftest.pytest_runtest_logreport(report(outcome="skipped"))
    conftest.pytest_runtest_logreport(report(when="teardown"))
    assert recorded == []


def test_xdist_workers_do_not_record(recorded: list[tuple],
                                     monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw0")
    conftest.pytest_runtest_logreport(report())
    assert recorded == []


def test_uses_crash_message_for_failures(recorded: list[tuple]) -> None:
    crash = SimpleNamespace(reprcrash=SimpleNamespace(message="AssertionError: assert 1 == 2"))
    conftest.pytest_runtest_logreport(report(outcome="failed", failed=True, longrepr=crash))
    assert recorded[0][3] == "AssertionError: assert 1 == 2"


def test_falls_back_to_error_line_when_crash_is_a_location(recorded: list[tuple]) -> None:
    crash = SimpleNamespace(reprcrash=SimpleNamespace(message="/repo/tests/test_a.py:16"))
    text = "def test_a(value):\nE       fixture 'value' not found\n>       available fixtures: x"
    conftest.pytest_runtest_logreport(report(when="setup", outcome="failed", failed=True,
                                             longrepr=crash, longreprtext=text))
    assert recorded[0][3] == "fixture 'value' not found"
