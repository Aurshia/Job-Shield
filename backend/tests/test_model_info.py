import json

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_reports_unavailable_when_files_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "project_root", tmp_path)
    body = client.get("/api/model-info").json()
    assert body["available"] is False
    assert len(body["missing"]) == 5
    assert body["test_metrics"] is None and body["validation_candidates"] is None
    assert body["limitations"]


def test_numbers_are_copied_from_the_report_files_only(monkeypatch, tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "reports" / "metrics").mkdir(parents=True)
    (tmp_path / "models" / "jobshield_metadata.json").write_text(json.dumps({
        "model": "svm", "params": {"C": "1.0"}, "trained_at": "2026-01-01T00:00:00+00:00", "sklearn": "1.0",
        "seed": 42, "input_fields": ["title"], "validation_metrics": {"precision": 0.11, "recall": 0.22, "f1": 0.33, "pr_auc": 0.44},
    }))
    (tmp_path / "reports" / "metrics" / "test_results.json").write_text(json.dumps({
        "test_metrics": {"precision": 0.5, "recall": 0.6, "f1": 0.7, "pr_auc": 0.8, "threshold": -1.0, "tp": 3, "fp": 2, "fn": 1, "tn": 90},
        "majority_baseline_test_metrics": {"precision": 0.0, "recall": 0.0, "f1": 0.0, "pr_auc": 0.04},
        "test_errors": {"false_positives": [{"text": "PRIVATE AD TEXT"}], "false_negatives": []},
    }))
    (tmp_path / "reports" / "metrics" / "split_summary.json").write_text(json.dumps({"rows_loaded": 10, "exact_duplicate_texts_removed": 1, "rows_after_dedup": 9, "splits": [], "leakage_checks": "ok"}))
    (tmp_path / "reports" / "metrics" / "eda_summary.json").write_text(json.dumps({"class_counts": {"real": 9, "fraudulent": 1}, "fraud_share": 0.1}))
    (tmp_path / "reports" / "metrics" / "validation_results.csv").write_text("id,model,params,precision,recall,f1,pr_auc,fp,fn\n1,svm,{},0.1,0.2,0.3,0.4,5,6\n")
    monkeypatch.setattr(settings, "project_root", tmp_path)

    body = client.get("/api/model-info").json()
    assert body["available"] is True and body["missing"] == []
    assert body["test_metrics"] == {"precision": 0.5, "recall": 0.6, "f1": 0.7, "pr_auc": 0.8, "threshold": -1.0}
    assert body["test_confusion_matrix"] == {"tp": 3, "fp": 2, "fn": 1, "tn": 90}
    assert body["majority_baseline_test"]["pr_auc"] == 0.04
    assert body["validation_metrics_selected"]["pr_auc"] == 0.44
    assert body["validation_candidates"][0]["pr_auc"] == "0.4"
    assert "PRIVATE AD TEXT" not in json.dumps(body)  # dataset text is never exposed


def test_real_files_match_the_metrics_on_disk():
    path = settings.project_root / "reports" / "metrics" / "test_results.json"
    if not path.exists():
        pytest.skip("Phase 2 results not present")
    on_disk = json.loads(path.read_text())["test_metrics"]
    body = client.get("/api/model-info").json()
    assert body["test_metrics"]["precision"] == on_disk["precision"]
    assert body["test_metrics"]["recall"] == on_disk["recall"]
    assert body["test_confusion_matrix"]["fn"] == on_disk["fn"]
