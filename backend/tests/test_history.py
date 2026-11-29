import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db import database
from app.main import app
from app.ml import service
from app.ml.predict import ARTIFACT

client = TestClient(app)
needs_model = pytest.mark.skipif(not ARTIFACT.exists(), reason="trained model not present")

AD = {
    "title": "Data Entry URGENT!!!",
    "description": (
        "No experience needed. Earn $500 per day from home. Pay a registration fee of $50 via Western Union "
        "to start. Contact us on WhatsApp or hr.jobs@gmail.com today. Limited positions, apply now!"
    ),
}
EXPLANATION = {
    "summary": "Some highlighted phrases are worth a closer look.",
    "summary_source": "template",
    "signals": [],
    "observations": [],
    "source": "template",
    "llm_status": "ollama_unavailable",
    "llm_model": None,
    "latency_ms": 5,
}


@pytest.fixture(autouse=True)
def temp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "db_path", tmp_path / "test.db")
    service.reset_cache()
    yield tmp_path / "test.db"
    service.reset_cache()


@needs_model
def test_nothing_is_stored_unless_the_user_saves():
    client.post("/api/analyze", json=AD)
    client.post("/api/explain", json=AD)
    assert client.get("/api/history").json()["total"] == 0


@pytest.mark.parametrize("extra", [{}, {"consent": False}, {"consent": "yes"}, {"consent": 1}, {"consent": "true"}])
def test_saving_needs_explicit_consent(extra):
    assert client.post("/api/history", json={**AD, **extra}).status_code == 422


@needs_model
def test_save_list_open_delete_cycle():
    r = client.post("/api/history", json={**AD, "consent": True, "explanation": EXPLANATION})
    assert r.status_code == 201
    new_id = r.json()["id"]

    listing = client.get("/api/history").json()
    assert listing["total"] == 1 and listing["items"][0]["id"] == new_id
    assert listing["items"][0]["status"] in {"flagged_for_review", "not_flagged"}

    record = client.get(f"/api/history/{new_id}").json()
    assert record["fields"]["description"] == AD["description"]
    assert record["analysis"]["status"] == listing["items"][0]["status"]
    assert record["explanation"]["llm_status"] == "ollama_unavailable"

    assert client.delete(f"/api/history/{new_id}").status_code == 204
    assert client.get(f"/api/history/{new_id}").status_code == 404
    assert client.delete(f"/api/history/{new_id}").status_code == 404
    assert client.get("/api/history").json()["total"] == 0


def test_result_comes_from_the_server_not_the_client(monkeypatch):
    forged = {**AD, "consent": True, "status": "not_flagged", "analysis": {"status": "not_flagged"}}
    assert client.post("/api/history", json=forged).status_code == 422  # unknown fields are rejected


def test_invalid_explanation_shape_is_rejected():
    assert client.post("/api/history", json={**AD, "consent": True, "explanation": {"summary": 1}}).status_code == 422


def test_invalid_ad_input_is_rejected():
    assert client.post("/api/history", json={"consent": True}).status_code == 422
    assert client.post("/api/history", json={"consent": True, "description": "x" * 20_001}).status_code == 422


def test_paging_limits():
    assert client.get("/api/history?limit=0").status_code == 422
    assert client.get("/api/history?limit=101").status_code == 422
    assert client.get("/api/history?offset=-1").status_code == 422
    assert client.get("/api/history?limit=5&offset=0").status_code == 200


def test_missing_ml_model_does_not_create_a_record(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "ARTIFACT_PATH", tmp_path / "missing.joblib")
    assert client.post("/api/history", json={**AD, "consent": True}).status_code == 503
    assert client.get("/api/history").json()["total"] == 0


def test_database_failure_returns_a_clear_503_without_ad_text(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "db_path", tmp_path)  # a directory cannot be opened as a database
    r = client.get("/api/history")
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "database_error"


@needs_model
def test_raw_ad_text_is_not_logged(capsys, caplog):
    secret = "ZZ-private-sentence-48213 " + AD["description"]
    client.post("/api/history", json={"title": "t", "description": secret, "consent": True})
    out = capsys.readouterr()
    assert "ZZ-private-sentence-48213" not in out.out + out.err + caplog.text


# ---------- feedback ----------
def test_feedback_without_an_analysis_is_allowed_and_holds_no_ad_text():
    r = client.post("/api/feedback", json={"opinion": "unsure", "shown_status": "not_flagged", "note": "hmm"})
    assert r.status_code == 201
    conn = sqlite3.connect(settings.db_path)
    cols = [row[1] for row in conn.execute("PRAGMA table_info(feedback)")]
    assert not {"title", "description", "company_profile", "requirements", "benefits"} & set(cols)
    row = conn.execute("SELECT opinion, shown_status, analysis_id FROM feedback").fetchone()
    assert row == ("unsure", "not_flagged", None)


@pytest.mark.parametrize("payload", [{"opinion": "scam"}, {}, {"opinion": "unsure", "analysis_id": 0}, {"opinion": "unsure", "note": "x" * 501}, {"opinion": "unsure", "extra": 1}])
def test_invalid_feedback_is_rejected(payload):
    assert client.post("/api/feedback", json=payload).status_code == 422


def test_feedback_for_unknown_analysis_is_404():
    assert client.post("/api/feedback", json={"opinion": "unsure", "analysis_id": 999}).status_code == 404


@needs_model
def test_deleting_an_analysis_deletes_its_feedback():
    new_id = client.post("/api/history", json={**AD, "consent": True}).json()["id"]
    for opinion in ("looks_legitimate", "looks_fraudulent", "unsure"):
        assert client.post("/api/feedback", json={"opinion": opinion, "analysis_id": new_id}).status_code == 201
    client.post("/api/feedback", json={"opinion": "unsure"})  # unlinked, stays
    client.delete(f"/api/history/{new_id}")
    conn = sqlite3.connect(settings.db_path)
    assert conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 1


def test_migrations_are_applied_once_and_tracked():
    with database.connection() as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == len(database.MIGRATIONS)
    with database.connection() as conn:  # second open must not fail or re-run
        assert conn.execute("PRAGMA user_version").fetchone()[0] == len(database.MIGRATIONS)


def test_cors_allows_delete_from_the_dev_ui():
    r = client.options(
        "/api/history/1",
        headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "DELETE"},
    )
    assert r.status_code == 200 and "DELETE" in r.headers["access-control-allow-methods"]
