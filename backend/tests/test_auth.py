from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def test_signup_and_login():
    r = client.post("/auth/signup", json={"email": "a@b.com", "password": "x"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert token

    r2 = client.post("/auth/login", data={"username": "a@b.com", "password": "x"})
    assert r2.status_code == 200
    assert r2.json()["access_token"]


