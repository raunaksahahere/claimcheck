from fastapi.testclient import TestClient

from claimcheck.api import EXAMPLE, app

client = TestClient(app)


def test_health_and_ui():
    assert client.get("/api/health").json()["status"] == "ok"
    r = client.get("/")
    assert r.status_code == 200 and "claimcheck" in r.text


def test_check_example_flags_the_planted_errors():
    r = client.post("/api/check", json=EXAMPLE)
    assert r.status_code == 200
    rep = r.json()
    types = {i["type"] for c in rep["claims"] for i in c["issues"]}
    assert {"DOSE", "MEDICATION", "TEMPORAL"} <= types
    assert rep["summary"]["risk"] == "high"
    assert any(o["category"] == "allergy" for o in rep["omissions"])


def test_validation():
    assert client.post("/api/check", json={"source": "", "summary": "x"}).status_code == 422
    assert client.post("/api/check", json={"source": "x" * 60_001, "summary": "x"}).status_code == 422
