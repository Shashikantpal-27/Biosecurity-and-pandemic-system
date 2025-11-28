from fastapi.testclient import TestClient
import src.services.api as api

client = TestClient(api.app)

def _auth():
    headers = {}
    if getattr(api, "API_KEY", ""):
        headers["x-api-key"] = api.API_KEY
    return headers

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_predict_basic():
    r = client.get("/predict", params={"days": 28}, headers=_auth())
    assert r.status_code == 200
    js = r.json()
    assert "probability" in js and 0.0 <= js["probability"] <= 1.0
    assert "risk_score" in js and 0.0 <= js["risk_score"] <= 100.0
    assert "level" in js and js["level"] in ["Low", "Medium", "High", "Critical"]

def test_metrics_endpoint():
    r = client.get("/metrics", params={"days": 28}, headers=_auth())
    assert r.status_code == 200
    js = r.json()
    assert "series" in js and isinstance(js["series"], dict)