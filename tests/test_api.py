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


def test_semantic_field_default_off_and_fallback(monkeypatch):
    import claimcheck.semantic as sem
    monkeypatch.setenv("CLAIMCHECK_NLI_MODEL", "/nonexistent/claimcheck-model")
    sem._CACHE.clear()
    ex = client.get("/api/example").json()
    assert client.post("/api/check", json=ex).json()["semantic"]["requested"] is False
    r = client.post("/api/check", json={**ex, "semantic": True})
    assert r.status_code == 200 and r.json()["semantic"]["notice"]
    sem._CACHE.clear()
