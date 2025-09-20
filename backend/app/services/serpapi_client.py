import os
import hashlib
import httpx
from typing import Any, Dict, List, Optional
from tenacity import retry, stop_after_attempt, wait_exponential

from app.db.client import fetch_search_cache, upsert_search_cache
from app.services.cache import MemoryCache, RateLimiter


SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")
RATE_LIMIT = int(os.getenv("SERPAPI_RATE_LIMIT_PER_MINUTE", "50"))

_mem_cache = MemoryCache()
_limiter = RateLimiter(RATE_LIMIT)


def _cache_key(category: str, query: str) -> str:
    return hashlib.sha256(f"{category}:{query}".encode()).hexdigest()


def _get_cached(category: str, query: str) -> Optional[Dict[str, Any]]:
    key = _cache_key(category, query)
    v = _mem_cache.get(key)
    if v:
        return v
    db = fetch_search_cache(query, category)
    if db:
        _mem_cache.set(key, db["response"], 300)
        return db["response"]
    return None


def _store_cache(category: str, query: str, response: Dict[str, Any], ttl: int):
    _mem_cache.set(_cache_key(category, query), response, ttl)
    upsert_search_cache(query, category, response, ttl)


@retry(wait=wait_exponential(multiplier=1, min=1, max=10), stop=stop_after_attempt(3))
def _get(url: str, params: Dict[str, Any]) -> Dict[str, Any]:
    _limiter.acquire()
    with httpx.Client(timeout=30) as client:
        r = client.get(url, params=params)
        if r.status_code != 200:
            print(f"SerpAPI Error: {r.status_code} - {r.text}")
        r.raise_for_status()
        return r.json()


def search_flights(query: str) -> List[Dict[str, Any]]:
    if not SERPAPI_KEY:
        return []
    cached = _get_cached("flights", query)
    if cached:
        return cached.get("results", [])
    
    # For Google Flights, we need to use a different approach since it requires specific parameters
    # Let's use the regular Google search instead for flight information
    params = {"engine": "google", "q": f"{query} flights booking", "api_key": SERPAPI_KEY}
    try:
        data = _get("https://serpapi.com/search", params)
        # Normalize minimal structure
        results = []
        for item in data.get("organic_results", []):
            results.append({
                "title": item.get("title"),
                "url": item.get("link"),
                "price": None,  # Google search doesn't provide direct pricing
                "rating": None,
                "coords": None,
                "opening_hours": None,
                "source": "serpapi",
                "snippet": item.get("snippet"),
            })
        _store_cache("flights", query, {"results": results}, 3600)
        return results
    except Exception as e:
        print(f"Flight search error: {e}")
        return []


def search_hotels(query: str) -> List[Dict[str, Any]]:
    if not SERPAPI_KEY:
        return []
    cached = _get_cached("hotels", query)
    if cached:
        return cached.get("results", [])
    
    # Use regular Google search for hotel information
    params = {"engine": "google", "q": f"{query} hotels booking", "api_key": SERPAPI_KEY}
    try:
        data = _get("https://serpapi.com/search", params)
        results = []
        for item in data.get("organic_results", []):
            results.append({
                "title": item.get("title"),
                "url": item.get("link"),
                "price": None,  # Google search doesn't provide direct pricing
                "rating": None,
                "coords": None,
                "opening_hours": None,
                "source": "serpapi",
                "snippet": item.get("snippet"),
            })
        _store_cache("hotels", query, {"results": results}, 3600)
        return results
    except Exception as e:
        print(f"Hotel search error: {e}")
        return []


def search_places(query: str, category: str) -> List[Dict[str, Any]]:
    if not SERPAPI_KEY:
        return []
    cache_query = f"{category}:{query}"
    cached = _get_cached("places", cache_query)
    if cached:
        return cached.get("results", [])
    params = {"engine": "google", "q": f"{query} {category}", "api_key": SERPAPI_KEY}
    data = _get("https://serpapi.com/search", params)
    results = []
    for item in data.get("organic_results", []):
        results.append({
            "title": item.get("title"),
            "snippet": item.get("snippet"),
            "url": item.get("link"),
            "rating": None,
            "price": None,
            "opening_hours": None,
            "coords": None,
            "images": item.get("images"),
            "source": "serpapi",
        })
    _store_cache("places", cache_query, {"results": results}, 86400)
    return results


