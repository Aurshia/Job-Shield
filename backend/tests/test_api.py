import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml import service
from app.ml.predict import ARTIFACT, predict_ad

client = TestClient(app)
needs_model = pytest.mark.skipif(not ARTIFACT.exists(), reason="trained model not present")

LEGIT = {
    "title": "Software Engineer",
    "company_profile": "We are a hospital software company with 200 staff.",
    "description": (
        "We are hiring a Python developer to build internal tools for clinicians. You will design APIs, "
        "write tests, review code and work with a small team in our Karachi office. Experience with SQL and Git is expected."
    ),
    "requirements": "3 years of Python and a degree in computer science.",
}
SUSPICIOUS = {
    "title": "Data Entry URGENT!!!",
    "description": (
        "No experience needed. Earn $500 per day from home. Pay a registration fee of $50 via Western Union "
        "to start. Send your bank account number and passport copy. Contact us on WhatsApp or hr.jobs@gmail.com "
        "today. Limited positions, apply now!"
    ),
}
RESPONSE_KEYS = {"status", "label", "message", "evidence", "evidence_note", "observations", "model", "disclaimer"}
STATES = {"flagged_for_review", "not_flagged", "insufficient_information"}


@pytest.fixture(autouse=True)
def fresh_model_cache():
    service.reset_cache()
    yield
    service.reset_cache()


@needs_model
def test_legitimate_example_returns_stable_json_from_the_live_model():
    r = client.post("/api/analyze", json=LEGIT)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == RESPONSE_KEYS
    assert body["status"] in {"flagged_for_review", "not_flagged"}
    assert body["model"]["version"] and body["model"]["trained_on"]


@needs_model
def test_suspicious_example_runs_the_model_and_returns_evidence_that_matches_the_text():
    r = client.post("/api/analyze", json=SUSPICIOUS)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in {"flagged_for_review", "not_flagged"}
    assert body["evidence"]
    for item in body["evidence"]:
        assert SUSPICIOUS[item["field"]][item["start"] : item["end"]] == item["text"]
    assert {"payment_request", "income_claim"} <= {i["category"] for i in body["evidence"]}


@needs_model
def test_api_decision_matches_direct_model_prediction():
    api_flagged = client.post("/api/analyze", json=SUSPICIOUS).json()["status"] == "flagged_for_review"
    assert api_flagged == predict_ad(SUSPICIOUS)["flagged"]


@needs_model
def test_no_fake_numeric_confidence_and_no_verdict_wording():
    body = client.post("/api/analyze", json=SUSPICIOUS).json()
    for banned in ("score", "probability", "confidence", "percent"):
        assert banned not in body
    assert body["label"] in {"Flagged for review", "Not flagged"}
    assert body["message"] in {service.MESSAGES["flagged_for_review"][1], service.MESSAGES["not_flagged"][1]}


def test_short_ad_is_insufficient_information_without_model():
    r = client.post("/api/analyze", json={"description": "Pay a fee to start work now"})
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "insufficient_information"
    assert body["model"] is None
    assert any(i["category"] == "payment_request" for i in body["evidence"])


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"description": "   "},
        {"title": None, "description": None},
        {"description": "x" * 20_001},
        {"title": "x" * 301},
        {"description": 123},
        {"unknown_field": "x"},
    ],
)
def test_invalid_inputs_return_422(payload):
    assert client.post("/api/analyze", json=payload).status_code == 422


def test_total_size_limit():
    payload = {"company_profile": "a" * 5_000, "description": "b" * 20_000, "requirements": "c" * 10_000, "benefits": "d" * 5_000, "title": "e" * 300}
    assert client.post("/api/analyze", json=payload).status_code == 422


def test_non_json_body_is_rejected():
    assert client.post("/api/analyze", content="not json", headers={"Content-Type": "application/json"}).status_code == 422


def test_missing_model_returns_clear_503(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "ARTIFACT_PATH", tmp_path / "missing.joblib")
    r = client.post("/api/analyze", json=LEGIT)
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "model_missing"


def test_incompatible_model_file_returns_clear_503(monkeypatch, tmp_path):
    bad = tmp_path / "bad.joblib"
    bad.write_bytes(b"this is not a model")
    monkeypatch.setattr(service, "ARTIFACT_PATH", bad)
    r = client.post("/api/analyze", json=LEGIT)
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "model_incompatible"


@needs_model
def test_model_is_loaded_once_and_reused():
    assert service.get_model() is service.get_model()


@needs_model
def test_analyze_and_health_work_when_ollama_is_stopped(monkeypatch):
    def refuse(*args, **kwargs):
        raise httpx.ConnectError("Ollama is stopped")

    monkeypatch.setattr("app.main.httpx.get", refuse)
    assert client.post("/api/analyze", json=LEGIT).status_code == 200
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["ollama"] == "unreachable"
    assert health.json()["model"] == "ok"


def test_cors_allows_post_from_the_dev_ui():
    r = client.options(
        "/api/analyze",
        headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"},
    )
    assert r.status_code == 200
    assert "POST" in r.headers["access-control-allow-methods"]
