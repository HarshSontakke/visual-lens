from fastapi.testclient import TestClient
from app.main import app

api = TestClient(app)

def test_rejects_non_image():
    r = api.post("/api/search", files={"file": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 400

def test_search_returns_ten():
    with open("tests/sample_shoe.jpg", "rb") as f:
        r = api.post("/api/search", files={"file": ("shoe.jpg", f, "image/jpeg")})
    assert r.status_code == 200 and len(r.json()["results"]) == 10