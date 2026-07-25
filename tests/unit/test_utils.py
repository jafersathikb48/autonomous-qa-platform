import re

import pytest
from hypothesis import given
from hypothesis import strategies as st

from framework.healing import score
from framework.utils import parse_price, slugify

pytestmark = pytest.mark.unit


@given(st.text())
def test_slugify_is_safe_and_idempotent(text: str) -> None:
    slug = slugify(text)
    assert re.fullmatch(r"[a-z0-9-]*", slug)
    assert slugify(slug) == slug


@given(st.integers(0, 10**7))
def test_parse_price_roundtrip(cents: int) -> None:
    assert parse_price(f"${cents / 100:.2f}") == cents / 100


def test_parse_price_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        parse_price("12 dollars")


def test_score_prefers_similar_element() -> None:
    target = {"tag": "button", "attrs": {"id": "login-button"}, "text": "Login", "parent": "form"}
    close = {"tag": "button", "attrs": {"id": "login-btn"}, "text": "Login", "parent": "form"}
    far = {"tag": "a", "attrs": {"id": "help"}, "text": "Help", "parent": "div"}
    assert score(target, close) > 0.8 > 0.5 > score(target, far)
