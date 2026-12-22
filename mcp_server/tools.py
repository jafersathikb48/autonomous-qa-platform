"""Plain functions behind the MCP tools, testable without an MCP client."""
import subprocess
import sys
from pathlib import Path

from ai.generator import generate_tests
from intelligence.store import flaky_tests
from intelligence.triage import summarize_failures as _summarize_failures

ROOT = Path(__file__).resolve().parents[1]
SPEC_DIR = ROOT / "specs"
SUITES = ("unit", "api", "ui", "playwright", "healing")
SUITE_TIMEOUT_SECONDS = 900


def run_suite(suite: str) -> dict:
    if suite not in SUITES:
        return {"error": f"suite must be one of {SUITES}"}
    try:
        done = subprocess.run([sys.executable, "-m", "pytest", "-m", suite, "-q"], cwd=ROOT,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=SUITE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return {"suite": suite, "error": f"timed out after {SUITE_TIMEOUT_SECONDS} seconds"}
    return {"suite": suite, "exit_code": done.returncode, "output": done.stdout[-2000:]}


def get_flaky_tests() -> list[dict]:
    return flaky_tests()


def summarize_failures() -> list[dict]:
    """Cluster recorded failures; takes no arguments so clients cannot pick a database path."""
    return _summarize_failures()


def generate_tests_from_spec(spec_path: str, requirement: str = "", offline: bool = False) -> dict:
    """Generate tests from an OpenAPI JSON file inside the project's specs/ folder.

    Candidates are validated against the live API in the spec's servers entry, or against a
    local stub built from the spec when offline is true.
    """
    spec = (ROOT / spec_path).resolve()
    if spec.suffix != ".json" or not spec.is_relative_to(SPEC_DIR):
        return {"accepted": False, "reason": "spec_path must be a .json file inside specs/"}
    if not spec.is_file():
        return {"accepted": False, "reason": f"spec not found: {spec_path}"}
    return generate_tests(str(spec), requirement, out_dir=str(ROOT / "generated"),
                          offline=offline)


__all__ = ["run_suite", "get_flaky_tests", "generate_tests_from_spec", "summarize_failures"]
