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


def check_source(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return [f"syntax error: {err.msg}"]
    problems = []
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        problems += [f"import not allowed: {n}" for n in names
                     if n.split(".")[0] not in ALLOWED_IMPORTS]
        if isinstance(node, ast.Name) and node.id in {"eval", "exec", "open", "__import__"}:
            problems.append(f"call not allowed: {node.id}")
    if not any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_") for n in tree.body):
        problems.append("no test functions")
    return problems


def run_against_mock(code: str, spec: dict) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp, serve(spec) as url:
        path = Path(tmp) / "test_candidate.py"
        path.write_text(code)
        env = {"PATH": os.environ.get("PATH", ""), "API_BASE_URL": url, "NO_PROXY": "127.0.0.1"}
        done = subprocess.run([sys.executable, "-m", "pytest", "-q", str(path), "--rootdir", tmp],
                              env=env, cwd=tmp, capture_output=True, text=True, timeout=120)
    return done.returncode == 0, done.stdout[-1500:]


def case_document(code: str) -> str:
    names = [n.name for n in ast.parse(code).body
             if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    rows = "\n".join(f"| TC{i:02d} | {n[5:].replace('_', ' ')} |" for i, n in enumerate(names, 1))
    return f"# Generated test cases\n\n| ID | Case |\n|---|---|\n{rows}\n"


def generate_tests(spec_path: str, requirement: str = "", out_dir: str = "generated",
                   provider: Provider | None = None) -> dict:
    spec = json.loads(Path(spec_path).read_text())
    code = (provider or get_provider()).generate(spec, requirement)
    problems = check_source(code)
    if problems:
        return {"accepted": False, "reason": "; ".join(problems)}
    passed, log = run_against_mock(code, spec)
    if not passed:
        return {"accepted": False, "reason": log}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "test_generated.py").write_text(code)
    (out / "test_cases.md").write_text(case_document(code))
    return {"accepted": True, "file": str(out / "test_generated.py")}


if __name__ == "__main__":
    print(generate_tests(sys.argv[1] if len(sys.argv) > 1 else "specs/posts.json"))
