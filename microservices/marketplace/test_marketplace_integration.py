import json
import os
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

BASE_URL = os.getenv("MARKETPLACE_URL", "http://localhost:8000")


def test_homepage_renders_three_books():
    with urlopen(f"{BASE_URL}/", timeout=5) as response:
        page = response.read().decode("utf-8")
    assert "<title>Online Books For You</title>" in page
    assert page.count("<li>") == 3


def test_homepage_accepts_category():
    with urlopen(f"{BASE_URL}/?category=science_fiction", timeout=5) as response:
        page = response.read().decode("utf-8")
    assert "Science Fiction books you may like" in page
    assert page.count("<li>") == 3


def test_api_returns_recommendations():
    url = f"{BASE_URL}/api/v1/recommendations?user_id=1&category=science_fiction&max_results=2"
    with urlopen(url, timeout=5) as response:
        assert response.status == 200
        books = json.load(response)
    assert len(books) == 2
    assert set(books[0]) == {"id", "title"}


def test_api_validation_error_422():
    url = f"{BASE_URL}/api/v1/recommendations?user_id=1&max_results=50"
    with pytest.raises(HTTPError) as exc_info:
        urlopen(url, timeout=5)
    assert exc_info.value.code == 422
