"""Plain functions behind the MCP tools, testable without an MCP client."""
import subprocess
import sys

from ai.generator import generate_tests
from intelligence.store import flaky_tests
from intelligence.triage import summarize_failures

SUITES = ("unit", "api", "ui", "playwright", "healing")


def run_suite(suite: str) -> dict:
    if suite not in SUITES:
        return {"error": f"suite must be one of {SUITES}"}
    done = subprocess.run([sys.executable, "-m", "pytest", "-m", suite, "-q"],
                          capture_output=True, text=True, timeout=900)
    return {"suite": suite, "exit_code": done.returncode, "output": done.stdout[-2000:]}


def get_flaky_tests() -> list[dict]:
    return flaky_tests()


def generate_tests_from_spec(spec_path: str, requirement: str = "") -> dict:
    return generate_tests(spec_path, requirement)


__all__ = ["run_suite", "get_flaky_tests", "generate_tests_from_spec", "summarize_failures"]
