"""Test-generation providers.

RuleBasedProvider derives tests from the spec offline and deterministically. AnthropicProvider
asks Claude and is used whenever ANTHROPIC_API_KEY is set.
"""
import json
import os
import re
from typing import Protocol

from dotenv import load_dotenv

load_dotenv()  # ANTHROPIC_API_KEY and ANTHROPIC_MODEL may come from .env, as documented
DEFAULT_MODEL = "claude-sonnet-5-5"


class Provider(Protocol):
    def generate(self, spec: dict, requirement: str) -> str: ...


class RuleBasedProvider:
    """One status-code test per GET operation in the spec, plus an unknown-path check."""

    def generate(self, spec: dict, requirement: str = "") -> str:
        lines = ["import os", "", "import requests", "", 'BASE = os.environ["API_BASE_URL"]', ""]
        wanted = re.findall(r"GET\s+(/[\w/{}-]+)", requirement, re.I)
        for path, operations in spec["paths"].items():
            if "get" not in operations or (wanted and path not in wanted):
                continue
            url = re.sub(r"\{[^}]+\}", "1", path)
            name = re.sub(r"\W+", "_", path).strip("_")
            lines += ["", f"def test_get_{name}() -> None:",
                      f'    response = requests.get(BASE + "{url}", timeout=10)',
                      "    assert response.status_code == 200", ""]
        lines += ["", "def test_unknown_path_is_404() -> None:",
                  '    response = requests.get(BASE + "/does-not-exist", timeout=10)',
                  "    assert response.status_code == 404", ""]
        return "\n".join(lines)


class AnthropicProvider:
    def generate(self, spec: dict, requirement: str = "") -> str:
        import anthropic

        prompt = ("Write pytest API tests using only os, requests and pytest. Read the base URL "
                  "from os.environ['API_BASE_URL']. Return Python code only.\n"
                  f"Requirement: {requirement}\nOpenAPI: {json.dumps(spec)}")
        reply = anthropic.Anthropic().messages.create(
            model=os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL), max_tokens=4000,
            messages=[{"role": "user", "content": prompt}])
        text = "".join(b.text for b in reply.content if b.type == "text")
        return re.sub(r"^```(?:python)?\s*|\s*```$", "", text.strip())


def get_provider() -> Provider:
    return AnthropicProvider() if os.getenv("ANTHROPIC_API_KEY") else RuleBasedProvider()
