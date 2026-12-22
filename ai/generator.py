"""Generate tests, then accept them only if they parse, pass a safety check and run.

The import check is a guard against mistakes, NOT a security sandbox.
"""
import ast
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from ai.mock_server import serve
from ai.providers import Provider, get_provider

ALLOWED_IMPORTS = {"os", "re", "pytest", "requests"}
ALLOWED_OS_ATTRIBUTES = {"environ", "getenv"}
FORBIDDEN_NAMES = {"eval", "exec", "open", "compile", "__import__", "getattr", "setattr",
                   "delattr", "globals", "locals", "vars", "input", "breakpoint"}
RUN_TIMEOUT_SECONDS = 120


def check_source(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return [f"syntax error: {err.msg}"]
    problems = []
    os_names = {"os"}  # names bound to the os module, including aliases such as "import os as o"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "os":
                    os_names.add(alias.asname or "os")
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
            if node.module == "os":  # "from os import system" would bypass the attribute check
                problems += [f"os.{a.name} not allowed" for a in node.names
                             if a.name not in ALLOWED_OS_ATTRIBUTES]
        problems += [f"import not allowed: {n}" for n in names
                     if n.split(".")[0] not in ALLOWED_IMPORTS]
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            problems.append(f"call not allowed: {node.id}")
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                problems.append(f"attribute not allowed: {node.attr}")
            if (isinstance(node.value, ast.Name) and node.value.id in os_names
                    and node.attr not in ALLOWED_OS_ATTRIBUTES):
                problems.append(f"os.{node.attr} not allowed")
    if not any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_") for n in tree.body):
        problems.append("no test functions")
    return problems


def run_against_mock(code: str, spec: dict) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp, serve(spec) as url:
        path = Path(tmp) / "test_candidate.py"
        path.write_text(code, encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "API_BASE_URL": url, "NO_PROXY": "127.0.0.1"}
        if "SYSTEMROOT" in os.environ:  # required for sockets and Python start-up on Windows
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                   str(path), "--rootdir", tmp]
        try:
            done = subprocess.run(command, env=env, cwd=tmp, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=RUN_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return False, f"candidate tests timed out after {RUN_TIMEOUT_SECONDS} seconds"
    return done.returncode == 0, done.stdout[-1500:]


def case_document(code: str) -> str:
    names = [n.name for n in ast.parse(code).body
             if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    rows = "\n".join(f"| TC{i:02d} | {n[5:].replace('_', ' ')} |" for i, n in enumerate(names, 1))
    return f"# Generated test cases\n\n| ID | Case |\n|---|---|\n{rows}\n"


def generate_tests(spec_path: str, requirement: str = "", out_dir: str = "generated",
                   provider: Provider | None = None) -> dict:
    try:
        spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        return {"accepted": False, "reason": f"cannot read spec {spec_path}: {err}"}
    if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
        return {"accepted": False, "reason": "spec has no 'paths' object"}
    try:
        code = (provider or get_provider()).generate(spec, requirement)
    except Exception as err:  # a provider or network failure is reported, not raised
        return {"accepted": False, "reason": f"provider error: {type(err).__name__}: {err}"}
    problems = check_source(code)
    if problems:
        return {"accepted": False, "reason": "; ".join(problems)}
    passed, log = run_against_mock(code, spec)
    if not passed:
        return {"accepted": False, "reason": log}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "test_generated.py").write_text(code, encoding="utf-8")
    (out / "test_cases.md").write_text(case_document(code), encoding="utf-8")
    return {"accepted": True, "file": str(out / "test_generated.py")}


def main(argv: list[str]) -> int:
    result = generate_tests(argv[0] if argv else "specs/posts.json",
                            argv[1] if len(argv) > 1 else "")
    print(result)
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
