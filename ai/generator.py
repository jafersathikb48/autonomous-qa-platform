"""Generate API tests, then accept them only if they parse, pass a safety check and pass.

The import check is a guard against mistakes, NOT a security sandbox.
"""
import argparse
import ast
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from ai.providers import Provider, get_provider
from ai.spec_stub import serve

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


PASSTHROUGH_ENV = ("SYSTEMROOT", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "REQUESTS_CA_BUNDLE",
                   "SSL_CERT_FILE")  # SYSTEMROOT is required for sockets on Windows


def spec_server(spec: dict) -> str | None:
    """Return the first server URL declared in the spec, without a trailing slash."""
    servers = spec.get("servers") or []
    url = servers[0].get("url", "") if servers and isinstance(servers[0], dict) else ""
    return url.rstrip("/") or None


def run_candidate(code: str, base_url: str) -> tuple[bool, str]:
    """Run candidate tests in a clean subprocess with API_BASE_URL pointing at base_url."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test_candidate.py"
        path.write_text(code, encoding="utf-8")
        env = {name: os.environ[name] for name in PASSTHROUGH_ENV if name in os.environ}
        env.update({"PATH": os.environ.get("PATH", ""), "API_BASE_URL": base_url})
        if base_url.startswith("http://127.0.0.1"):
            env["NO_PROXY"] = "127.0.0.1"
        command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                   str(path), "--rootdir", tmp]
        try:
            done = subprocess.run(command, env=env, cwd=tmp, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=RUN_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return False, f"candidate tests timed out after {RUN_TIMEOUT_SECONDS} seconds"
    return done.returncode == 0, done.stdout[-1500:]


def validate(code: str, spec: dict, base_url: str | None, offline: bool) -> tuple[bool, str, str]:
    """Run the candidate against the live API, or against the local spec stub when offline."""
    if offline:
        with serve(spec) as url:
            passed, log = run_candidate(code, url)
        return passed, log, "local spec stub"
    target = base_url or spec_server(spec)
    if not target:
        return False, "spec declares no servers; pass base_url or use offline mode", ""
    passed, log = run_candidate(code, target)
    return passed, log, target


def case_document(code: str) -> str:
    names = [n.name for n in ast.parse(code).body
             if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    rows = "\n".join(f"| TC{i:02d} | {n[5:].replace('_', ' ')} |" for i, n in enumerate(names, 1))
    return f"# Generated test cases\n\n| ID | Case |\n|---|---|\n{rows}\n"


def generate_tests(spec_path: str, requirement: str = "", out_dir: str = "generated",
                   provider: Provider | None = None, base_url: str | None = None,
                   offline: bool = False) -> dict:
    """Generate tests, check them statically, then run them against the API they describe.

    By default the candidate runs against the live API (base_url, or the spec's first server).
    offline=True runs it against a local stub built from the spec, for deterministic checks.
    """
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
    passed, log, target = validate(code, spec, base_url, offline)
    if not passed:
        return {"accepted": False, "reason": log, "validated_against": target}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "test_generated.py").write_text(code, encoding="utf-8")
    (out / "test_cases.md").write_text(case_document(code), encoding="utf-8")
    return {"accepted": True, "file": str(out / "test_generated.py"), "validated_against": target}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", nargs="?", default="specs/posts.json")
    parser.add_argument("requirement", nargs="?", default="",
                        help='optional focus, for example "GET /posts/{id}"')
    parser.add_argument("--offline", action="store_true",
                        help="validate against a local stub built from the spec")
    args = parser.parse_args(argv)
    result = generate_tests(args.spec, args.requirement, offline=args.offline)
    print(result)
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
