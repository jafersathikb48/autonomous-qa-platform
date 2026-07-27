import pytest
import requests
from jsonschema import validate

from framework.config import settings

pytestmark = pytest.mark.api

POST = {"type": "object", "required": ["userId", "id", "title", "body"],
        "properties": {"userId": {"type": "integer"}, "id": {"type": "integer"},
                       "title": {"type": "string"}, "body": {"type": "string"}}}


def url(path: str) -> str:
    return f"{settings.api_url}{path}"


def test_list_posts_matches_schema() -> None:
    response = requests.get(url("/posts"), timeout=15)
    assert response.status_code == 200
    validate(response.json(), {"type": "array", "minItems": 1, "items": POST})


@pytest.mark.parametrize("post_id", [1, 50, 100])
def test_get_post(post_id: int) -> None:
    response = requests.get(url(f"/posts/{post_id}"), timeout=15)
    assert response.status_code == 200
    validate(response.json(), POST)
    assert response.json()["id"] == post_id


def test_create_post() -> None:
    response = requests.post(url("/posts"), json={"title": "t", "body": "b", "userId": 1},
                             timeout=15)
    assert response.status_code == 201
    assert response.json()["title"] == "t"


@pytest.mark.parametrize("path", ["/posts/0", "/posts/999999", "/posts/abc", "/nope"])
def test_missing_resources(path: str) -> None:
    assert requests.get(url(path), timeout=15).status_code == 404
