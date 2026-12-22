import json
from pathlib import Path

import pytest

from ai.generator import check_source, generate_tests
from ai.mock_server import respond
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


def test_mcp_rejects_spec_outside_specs_folder() -> None:
    result = tools.generate_tests_from_spec("../README.md")
    assert result["accepted"] is False
    assert "specs/" in result["reason"]


def test_checker_blocks_os_calls_and_dunder_access() -> None:
    assert any("os.system" in p for p in check_source(
        "import os\ndef test_x():\n    os.system('echo hi')"))
    assert any("__class__" in p for p in check_source(
        "def test_x():\n    assert ().__class__"))
    assert any("getattr" in p for p in check_source(
        "def test_x():\n    getattr(object, 'x', None)"))


def test_checker_accepts_environment_lookup() -> None:
    code = "import os\nimport requests\n\ndef test_x():\n    assert os.environ['API_BASE_URL']\n"
    assert check_source(code) == []


def test_mock_server_answers_from_spec() -> None:
    spec = json.loads(Path("specs/posts.json").read_text(encoding="utf-8"))
    status, body = respond(spec, "/posts/1")
    assert status == 200 and body["id"] == 1
    assert respond(spec, "/nope")[0] == 404


def test_mock_server_skips_operations_without_200() -> None:
    spec = {"paths": {"/x": {"get": {"responses": {"404": {"description": "missing"}}}}}}
    assert respond(spec, "/x")[0] == 404


def test_skipped_runs_are_not_flips(tmp_path: Path) -> None:
    db = str(tmp_path / "h.db")
    for i in range(10):
        record("sometimes_skipped", "skipped" if i % 2 else "passed", 0.1, db=db)
    assert flaky_tests(db) == []


def test_checker_blocks_os_aliases_and_from_imports() -> None:
    assert any("os.system" in p for p in check_source(
        "import os as o\ndef test_x():\n    o.system('echo hi')"))
    assert any("os.system" in p for p in check_source(
        "from os import system\ndef test_x():\n    system('echo hi')"))
    assert check_source("from os import environ\ndef test_x():\n    assert environ") == []


class FailingProvider:
    def generate(self, spec: dict, requirement: str = "") -> str:
        raise ConnectionError("network down")


def test_provider_failure_is_reported_not_raised(tmp_path: Path) -> None:
    result = generate_tests("specs/posts.json", out_dir=str(tmp_path), provider=FailingProvider())
    assert result["accepted"] is False
    assert "provider error: ConnectionError" in result["reason"]


def test_invalid_spec_is_reported(tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    assert "cannot read spec" in generate_tests(str(broken), provider=MockProvider())["reason"]
    no_paths = tmp_path / "no_paths.json"
    no_paths.write_text("{}", encoding="utf-8")
    assert "paths" in generate_tests(str(no_paths), provider=MockProvider())["reason"]


def test_min_runs_counts_runs_across_revisions(tmp_path: Path) -> None:
    db = str(tmp_path / "h.db")
    for revision in ("a", "b"):  # 4 runs in total, below the default minimum of 5
        for outcome in ("passed", "failed"):
            record("flips", outcome, 0.1, revision=revision, db=db)
    assert flaky_tests(db) == []
    assert [r["test"] for r in flaky_tests(db, min_runs=4)] == ["flips"]
