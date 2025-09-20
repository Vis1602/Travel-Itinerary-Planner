import os
from app.services import serpapi_client


def test_serpapi_functions_exist():
    assert callable(serpapi_client.search_flights)
    assert callable(serpapi_client.search_hotels)
    assert callable(serpapi_client.search_places)


def test_serpapi_returns_list_without_key(monkeypatch):
    # Without key, functions should return empty list safely
    monkeypatch.setenv("SERPAPI_KEY", "")
    assert serpapi_client.search_flights("test") == []
    assert serpapi_client.search_hotels("test") == []
    assert serpapi_client.search_places("paris", "attractions") == []


