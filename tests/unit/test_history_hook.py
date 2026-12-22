from types import SimpleNamespace

import pytest

import conftest

pytestmark = pytest.mark.unit


def report(**overrides) -> SimpleNamespace:
    base = {"when": "call", "outcome": "passed", "failed": False, "nodeid": "t::x",
            "duration": 0.1, "longrepr": None}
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
