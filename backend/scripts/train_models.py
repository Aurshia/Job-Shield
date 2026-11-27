"""Milestones 5-7: train, tune on validation only, pick one model, test once, save.

Run from the project root:
    python backend/scripts/train_models.py            # baseline, Logistic Regression, Linear SVM
    python backend/scripts/train_models.py --rf       # also a Random Forest (slower)
"""
import argparse
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.modeling import (  # noqa: E402
    SEED,
    choose_threshold,
    make_pipeline,
    metrics_at,
    score,
    score_type,
)
from app.ml.preprocess import FIELDS  # noqa: E402

DATA = ROOT / "data" / "processed"
MET = ROOT / "reports" / "metrics"
MODELS = ROOT / "models"
MIN_PRECISION = 0.60


def load(name):
    return pd.read_csv(DATA / f"{name}.csv", keep_default_na=False)


def error_examples(frame, scores, threshold, n=8):
    pred = scores >= threshold
    y = frame["fraudulent"].to_numpy()
    fp = frame[(pred) & (y == 0)].assign(score=scores[(pred) & (y == 0)]).sort_values("score", ascending=False).head(n)
    fn = frame[(~pred) & (y == 1)].assign(score=scores[(~pred) & (y == 1)]).sort_values("score").head(n)

    def rows(part):
        return [
            {"job_id": int(r.job_id), "score": round(float(r.score), 4), "text": r.text[:300]}
            for r in part.itertuples()
        ]

    return {"false_positives": rows(fp), "false_negatives": rows(fn)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rf", action="store_true", help="also train a Random Forest")
    ap.add_argument("--force-retest", action="store_true", help="evaluate on the test set again")
    args = ap.parse_args()

    for name in ("train", "val", "test"):
        if not (DATA / f"{name}.csv").exists():
            raise SystemExit("Run python backend/scripts/make_splits.py first.")
    MET.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    test_file = MET / "test_results.json"
    if test_file.exists() and not args.force_retest:
        raise SystemExit(
            "The test set was already evaluated (reports/metrics/test_results.json exists). "
            "Use --force-retest only if you must, and note it in PROJECT_STATUS.md."
        )

    train, val, test = load("train"), load("val"), load("test")
    y_tr, y_va = train["fraudulent"].to_numpy(), val["fraudulent"].to_numpy()
    print(f"train={len(train)} val={len(val)} test={len(test)} (test is not touched until the end)")

    # ---- candidate list ----
    candidates = [("majority", {})]
    for C in (0.1, 1.0, 10.0):
        for cw in (None, "balanced"):
            candidates.append(("logreg", {"C": C, "class_weight": cw}))
            candidates.append(("svm", {"C": C, "class_weight": cw}))
    if args.rf:
        candidates.append(("rf", {}))

    # ---- fit on train, score and tune on validation ----
    results, fitted = [], {}
    for i, (kind, params) in enumerate(candidates):
        t0 = time.time()
        pipe = make_pipeline(kind, **params)
        pipe.fit(train["text"], y_tr)
        s_va = score(pipe, val["text"])
        if kind == "majority":
            thr = 1.0  # predicts "real" for everything
            rule = "baseline: always predicts the majority class"
        else:
            thr, rule = choose_threshold(y_va, s_va, MIN_PRECISION)
        m = metrics_at(y_va, s_va, thr)
        entry = {"id": i, "model": kind, "params": {k: str(v) for k, v in params.items()}, "threshold_rule": rule, **m}
        results.append(entry)
        fitted[i] = (pipe, s_va)
        print(f"[{i:>2}] {kind:8} {str(params):42} PR-AUC={m['pr_auc']:.3f} P={m['precision']:.2f} R={m['recall']:.2f} F1={m['f1']:.2f} FP={m['fp']} FN={m['fn']}  ({time.time()-t0:.0f}s)")

    pd.DataFrame(results).to_csv(MET / "validation_results.csv", index=False)

    # ---- selection (validation only): best PR-AUC among real models ----
    real = [r for r in results if r["model"] != "majority"]
    best = max(real, key=lambda r: (r["pr_auc"], r["f1"]))
    pipe, s_va = fitted[best["id"]]
    thr = best["threshold"]
    selection = {
        "selected": best,
        "selection_rule": "highest validation PR-AUC (ties: higher F1); threshold = highest recall with precision >= "
        f"{MIN_PRECISION} on validation. Reason: a missed scam costs more than an extra manual review.",
        "validation_errors": error_examples(val, s_va, thr),
    }
    (MET / "model_selection.json").write_text(json.dumps(selection, indent=2), encoding="utf-8")
    print("\nSelected (validation only):", best["model"], best["params"], "threshold", thr)

    # ---- single evaluation on the untouched test set ----
    s_te = score(pipe, test["text"])
    test_metrics = metrics_at(test["fraudulent"].to_numpy(), s_te, thr)
    baseline_te = metrics_at(test["fraudulent"].to_numpy(), np.full(len(test), train["fraudulent"].mean()), 1.0)
    test_out = {
        "model": best["model"],
        "params": best["params"],
        "test_metrics": test_metrics,
        "majority_baseline_test_metrics": baseline_te,
        "test_errors": error_examples(test, s_te, thr),
        "note": "Evaluated once, after model and threshold were fixed on validation.",
    }
    test_file.write_text(json.dumps(test_out, indent=2), encoding="utf-8")
    print("TEST metrics:", test_metrics)

    # ---- save the trusted pipeline with metadata ----
    split_info = json.loads((MET / "split_summary.json").read_text(encoding="utf-8"))
    artifact = {
        "pipeline": pipe,
        "threshold": float(thr),
        "score_type": score_type(pipe),
        "metadata": {
            "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(),
            "sklearn": sklearn.__version__,
            "seed": SEED,
            "model": best["model"],
            "params": best["params"],
            "input_fields": FIELDS,
            "text_builder": "app.ml.preprocess.build_text",
            "splits": split_info["splits"],
            "validation_metrics": {k: best[k] for k in ("threshold", "precision", "recall", "f1", "pr_auc", "tp", "fp", "fn", "tn")},
            "test_metrics": test_metrics,
            "limitations": "EMSCAD ads (about 2012-2014, English). Flags ads for review; not proof of fraud.",
        },
    }
    joblib.dump(artifact, MODELS / "jobshield_pipeline.joblib")
    (MODELS / "jobshield_metadata.json").write_text(json.dumps(artifact["metadata"], indent=2), encoding="utf-8")
    print("Saved model to", MODELS / "jobshield_pipeline.joblib")


if __name__ == "__main__":
    main()
