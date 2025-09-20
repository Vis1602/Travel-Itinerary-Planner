from fastapi.testclient import TestClient
from app.main import app
from app.routes.auth import create_jwt_token


client = TestClient(app)


def test_generate_placeholder(monkeypatch):
    # Mock SerpAPI client to avoid network calls
    monkeypatch.setenv("SERPAPI_KEY", "")

    token = create_jwt_token("test@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "destination": "Paris, France",
        "start_date": "2025-10-10",
        "end_date": "2025-10-14",
        "party_size": 2,
        "travel_style": "standard",
        "budget_tier": "standard",
        "dietary_preferences": ["none"],
        "interests": ["history", "food"],
        "transport_preference": "mixed",
    }
    r = client.post("/itineraries/generate", json=payload, headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert data["destination"] == payload["destination"]
    assert "days" in data


