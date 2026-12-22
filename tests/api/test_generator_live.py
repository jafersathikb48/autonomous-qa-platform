"""The offline rule-based generator's output, validated against the live public API."""
from pathlib import Path

import pytest

from ai.generator import generate_tests
from ai.providers import RuleBasedProvider

pytestmark = pytest.mark.api


def test_rule_based_output_passes_against_live_api(tmp_path: Path) -> None:
    result = generate_tests("specs/posts.json", out_dir=str(tmp_path), provider=RuleBasedProvider())
    assert result["accepted"], result
    assert result["validated_against"] == "https://jsonplaceholder.typicode.com"
    assert (tmp_path / "test_generated.py").exists()
