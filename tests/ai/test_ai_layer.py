from pathlib import Path

import pytest

from ai.generator import check_source, generate_tests
from ai.providers import MockProvider
from intelligence.classifier import FailureClassifier
from intelligence.store import flaky_tests, record
from intelligence.triage import summarize_failures
from mcp_server import tools

pytestmark = pytest.mark.unit


def test_mock_generator_output_is_accepted(tmp_path: Path) -> None:
    result = generate_tests("specs/posts.json", out_dir=str(tmp_path), provider=MockProvider())
    assert result["accepted"], result
    assert (tmp_path / "test_cases.md").exists()


def test_unsafe_code_is_rejected() -> None:
    assert check_source("import subprocess\ndef test_x():\n    pass")
    assert check_source("def test_x(:\n")


def test_flaky_detected_only_when_it_flips(tmp_path: Path) -> None:
    db = str(tmp_path / "h.db")
    for i in range(10):
        record("flaky", "passed" if i % 2 else "failed", 0.1, "TimeoutException", db=db)
        record("stable", "passed", 0.1, db=db)
    assert [r["test"] for r in flaky_tests(db)] == ["flaky"]
    assert summarize_failures(db)[0]["failures"] == 5


def test_classifier_explains() -> None:
    verdict = FailureClassifier().classify("ConnectionError: connection refused")
    assert verdict["cause"] == "environment"
    assert verdict["because"]


def test_mcp_rejects_unknown_suite() -> None:
    assert "error" in tools.run_suite("rm -rf")
