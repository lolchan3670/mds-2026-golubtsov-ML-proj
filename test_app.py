from fastapi.testclient import TestClient

from app import app
from model import evaluate, passed

client = TestClient(app)


def test_service():
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/version").json()["version"] == "v2"
    response = client.post("/predict", json={"quiz": 8, "lab": 0})
    assert response.json()["repeat"] == 1
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_bad_input():
    for value in [-1, 11, True, "<script>alert(1)</script>"]:
        assert client.post("/predict", json={"quiz": value, "lab": 2}).status_code == 422
    assert client.post("/predict").status_code == 422


def test_gate():
    for version in ["v1", "v2"]:
        _, cases, score = evaluate(version)
        assert bool(passed(cases, score)) == (version == "v2")
