"""Real model and dataset facts, read from the files written by the Phase 2 scripts.

Nothing here is typed in by hand: if a file is missing the field is reported as unavailable.
"""
import csv
import json

from app.core.config import settings

LIMITATIONS = [
    "EMSCAD contains English job ads from roughly 2012-2014 and does not show how well the model works on current Pakistani job ads.",
    "'Fraudulent' is a dataset label, not legal proof. A flag means the ad resembles labelled fraudulent ads.",
    "Offline text analysis cannot verify an employer's identity, a company registration or whether a vacancy exists.",
    "False positives and false negatives are unavoidable. 'Not flagged' does not mean an ad is safe.",
]


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _read_candidates(path):
    try:
        with path.open(encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
    except OSError:
        return None
    keep = ("id", "model", "params", "precision", "recall", "f1", "pr_auc", "fp", "fn")
    return [{k: r.get(k) for k in keep} for r in rows]


def get_model_info():
    root = settings.project_root
    meta = _read_json(root / "models" / "jobshield_metadata.json")
    test = _read_json(root / "reports" / "metrics" / "test_results.json")
    split = _read_json(root / "reports" / "metrics" / "split_summary.json")
    eda = _read_json(root / "reports" / "metrics" / "eda_summary.json")
    candidates = _read_candidates(root / "reports" / "metrics" / "validation_results.csv")
    selection = _read_json(root / "reports" / "metrics" / "model_selection.json")

    missing = [name for name, value in (
        ("models/jobshield_metadata.json", meta), ("reports/metrics/test_results.json", test),
        ("reports/metrics/split_summary.json", split), ("reports/metrics/eda_summary.json", eda),
        ("reports/metrics/validation_results.csv", candidates),
    ) if value is None]

    model = None
    if meta:
        model = {
            "name": meta.get("model"),
            "params": meta.get("params"),
            "trained_at": meta.get("trained_at"),
            "sklearn": meta.get("sklearn"),
            "seed": meta.get("seed"),
            "input_fields": meta.get("input_fields"),
            "threshold_rule": (selection or {}).get("selection_rule"),
        }
    test_block = baseline = confusion = None
    if test:
        tm = test.get("test_metrics") or {}
        test_block = {k: tm.get(k) for k in ("precision", "recall", "f1", "pr_auc", "threshold")}
        baseline = {k: (test.get("majority_baseline_test_metrics") or {}).get(k) for k in ("precision", "recall", "f1", "pr_auc")}
        confusion = {k: tm.get(k) for k in ("tp", "fp", "fn", "tn")}
    validation = None
    if meta and meta.get("validation_metrics"):
        validation = {k: meta["validation_metrics"].get(k) for k in ("precision", "recall", "f1", "pr_auc")}
    data = None
    if split and eda:
        data = {
            "rows_loaded": split.get("rows_loaded"),
            "exact_duplicate_texts_removed": split.get("exact_duplicate_texts_removed"),
            "rows_after_dedup": split.get("rows_after_dedup"),
            "class_counts_original": eda.get("class_counts"),
            "fraud_share_original": eda.get("fraud_share"),
            "splits": split.get("splits"),
            "leakage_checks": split.get("leakage_checks"),
        }
    return {
        "available": not missing,
        "missing": missing,
        "model": model,
        "validation_metrics_selected": validation,
        "test_metrics": test_block,
        "test_confusion_matrix": confusion,
        "majority_baseline_test": baseline,
        "validation_candidates": candidates,
        "data": data,
        "limitations": LIMITATIONS,
    }
